import os
import json
import random
import re
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'adaptive_ai_interview_secure_key_2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# --- DATABASE MODELS ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    histories = db.relationship('InterviewHistory', backref='user', lazy=True)

class InterviewHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.String(50), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    course = db.Column(db.String(150), nullable=True)
    target_role = db.Column(db.String(150), nullable=False)
    interested_area = db.Column(db.String(150), nullable=True)
    skills = db.Column(db.String(256), nullable=True)
    
    total_score = db.Column(db.Float, nullable=False)
    average_score = db.Column(db.Float, nullable=False)
    tech_score = db.Column(db.Float, nullable=True)
    comm_score = db.Column(db.Float, nullable=True)
    hr_score = db.Column(db.Float, nullable=True)
    overall_rating = db.Column(db.String(50), nullable=False) # Excellent, Good, Needs Improvement
    results_json = db.Column(db.Text, nullable=False) # JSON payload

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Initialize Database
with app.app_context():
    db.create_all()

# --- QUESTION BANKS ---

HR_QUESTIONS = {
    "easy": [
        "Why are you interested in pursuing a career in this specific field?",
        "What are your top 2 or 3 greatest strengths, and how do they help you professionally?",
        "How do you prioritize your daily tasks when managing multiple tasks at once?"
    ],
    "medium": [
        "Describe a challenging workplace or project situation you faced and how you successfully resolved it.",
        "What do you consider to be your biggest professional weakness, and how are you actively improving it?",
        "Tell me about a time you had a disagreement with a team member. How did you handle communication?"
    ],
    "hard": [
        "Describe a time when a project or initiative failed or missed expectations. What root causes did you identify, and what did you learn?",
        "Where do you see your career evolving in 3 to 5 years, and how does this target role align with your long-term roadmap?",
        "How do you handle unexpected stress, tight deadlines, or high-pressure stakes in a critical delivery phase?"
    ]
}

ROLE_QUESTIONS = {
    "Python Developer": {
        "easy": [
            "What is the difference between a list and a tuple in Python, and when would you use each?",
            "Explain Python decorators and provide a practical use case where you would apply one.",
            "How does memory management work in Python, and what is the role of the Garbage Collector?"
        ],
        "medium": [
            "Describe the difference between deep copy and shallow copy in Python.",
            "Explain how Python handles multithreading vs multiprocessing and what GIL (Global Interpreter Lock) implies.",
            "How do list comprehensions and generator expressions differ in terms of memory efficiency?"
        ],
        "hard": [
            "How would you optimize a slow Python backend endpoint processing high-volume dataset streams?",
            "Explain metaclasses in Python and how they differ from class inheritance.",
            "Describe how you would design a scalable asynchronous worker pipeline using Asyncio and Celery."
        ]
    },
    "Web Developer": {
        "easy": [
            "What is the Document Object Model (DOM), and how does JavaScript manipulate DOM nodes?",
            "Explain the difference between LocalStorage, SessionStorage, and Cookies.",
            "What are RESTful APIs, and what HTTP methods are standard for CRUD operations?"
        ],
        "medium": [
            "Explain Cross-Origin Resource Sharing (CORS) and how to resolve CORS issues securely.",
            "Compare client-side rendering (CSR) with server-side rendering (SSR) in modern web applications.",
            "What is Cross-Site Scripting (XSS), and what mechanisms prevent it in web applications?"
        ],
        "hard": [
            "How would you optimize Web Vitals (LCP, CLS, INP) for a media-heavy web application?",
            "Describe how WebSockets maintain real-time bidirectional state compared to HTTP long polling.",
            "Explain how browser caching, Service Workers, and CDN edge caching work together in progressive web apps."
        ]
    },
    "Data Analyst": {
        "easy": [
            "What is data cleaning, and why is it the most critical step before analysis?",
            "Explain the difference between INNER JOIN, LEFT JOIN, RIGHT JOIN, and FULL OUTER JOIN in SQL.",
            "What metrics do you track to summarize distributions (Mean, Median, Mode, Standard Deviation)?"
        ],
        "medium": [
            "How do you deal with missing data, duplicates, and outliers in a business dataset?",
            "Explain the concept of Group By and Aggregation in Pandas or SQL with a business analytical example.",
            "How do you design an executive dashboard to communicate actionable insights to non-technical stakeholders?"
        ],
        "hard": [
            "Describe how you would design an A/B test experiment for a product feature launch and measure statistical significance.",
            "How do you detect and correct data drift or bias in reporting pipelines?",
            "Explain window functions (e.g. ROW_NUMBER, RANK, LEAD, LAG) in SQL and when you would use them for cohort analysis."
        ]
    },
    "Business Analyst": {
        "easy": [
            "What is the main difference between functional and non-functional requirements?",
            "How do you gather business requirements from non-technical business stakeholders?",
            "What key components belong in a Business Requirements Document (BRD)?"
        ],
        "medium": [
            "How do you conduct a Gap Analysis when upgrading or replacing a business software platform?",
            "Describe the STAR method and how you use SWOT analysis to evaluate business opportunities.",
            "How do you resolve conflicting business requirements between different department leaders?"
        ],
        "hard": [
            "Describe how you structure a Cost-Benefit Analysis and ROI projection for enterprise tech migrations.",
            "How do you construct process mapping diagrams (BPMN) to optimize inefficient operational workflows?",
            "How do you manage scope creep during agile product iterations?"
        ]
    },
    "Mechanical Engineer": {
        "easy": [
            "Explain the fundamental difference between Stress and Strain.",
            "What is Hooke's Law and how is it applied in structural engineering design?",
            "What are the main differences between thermodynamics 1st and 2nd laws?"
        ],
        "medium": [
            "Explain the Fatigue Failure concept and S-N Curves in mechanical design components.",
            "How do CAD design constraints, tolerances, and GD&T (Geometric Dimensioning and Tolerancing) ensure manufacturing quality?",
            "Describe finite element analysis (FEA) and how you interpret mesh convergence."
        ],
        "hard": [
            "How would you select materials and thermal dissipation mechanisms for high-temperature turbine components?",
            "Describe fluid-structure interaction dynamics and how computational fluid dynamics (CFD) optimizes aerodynamic profiles.",
            "How do you conduct failure mode and effects analysis (FMEA) for high-precision mechanical assemblies?"
        ]
    },
    "Marketing Executive": {
        "easy": [
            "What is the Marketing Mix (4 Ps / 7 Ps) and how does it guide a brand strategy?",
            "Explain Customer Acquisition Cost (CAC) vs Customer Lifetime Value (CLV).",
            "What is the role of SEO (Search Engine Optimization) in organic content marketing?"
        ],
        "medium": [
            "How do you plan and execute a multi-channel digital campaign with a limited budget?",
            "Explain how email marketing automation sequences convert leads into active customers.",
            "What KPIs (Key Performance Indicators) do you monitor to measure social media campaign ROI?"
        ],
        "hard": [
            "How would you reposition a brand facing declining market share due to aggressive competitor disruption?",
            "Describe an omnichannel conversion funnel optimization strategy using data attribution models.",
            "How do you leverage market segmentation and behavioral analytics to launch a new product category?"
        ]
    }
}

# --- HELPER: CUSTOM ROLE GENERATOR ---
def generate_custom_role_questions(role_name):
    role_lower = role_name.lower()
    
    easy = [
        f"What fundamental skills and principles are essential to excel as a {role_name}?",
        f"Can you explain your background and how your past project work prepares you for a {role_name} role?",
        f"What tools or software platforms do you rely on most in your daily work as a {role_name}?"
    ]
    
    medium = [
        f"Describe a complex problem or project you tackled specifically in your capacity as a {role_name}.",
        f"How do you stay updated with industry trends, best practices, and technological advancements relevant to a {role_name}?",
        f"How do you handle quality control, error resolution, and efficiency when executing tasks as a {role_name}?"
    ]
    
    hard = [
        f"If assigned to lead a high-stakes, time-sensitive project as a {role_name}, how would you structure your workflow and mitigate risks?",
        f"Describe a scenario where you had to innovate or implement an unconventional approach to overcome a technical or operational bottleneck in {role_name}.",
        f"How do you evaluate success and ROI in projects managed by a {role_name}?"
    ]
    
    # Keyword custom enhancements
    if any(kw in role_lower for kw in ["cloud", "devops", "aws", "azure", "docker"]):
        medium[0] = f"How do you ensure deployment reliability, zero-downtime, and infrastructure scalability for {role_name} responsibilities?"
        hard[0] = f"Describe how you design automated CI/CD pipelines, container orchestration, and incident recovery strategies as a {role_name}."
    elif any(kw in role_lower for kw in ["cyber", "security", "infosec", "network"]):
        medium[0] = f"What security frameworks (NIST, ISO) and vulnerability assessment methods do you use as a {role_name}?"
        hard[0] = f"Describe your incident response strategy when handling zero-day exploits, data breaches, or unauthorized intrusion events as a {role_name}."
    elif any(kw in role_lower for kw in ["ai", "machine learning", "data scientist", "deep learning"]):
        medium[0] = f"How do you handle dataset preprocessing, model evaluation metrics, and hyperparameter tuning as a {role_name}?"
        hard[0] = f"Describe how you deploy ML/AI models to production, prevent data drift, and maintain low latency inference as a {role_name}."

    return {"easy": easy, "medium": medium, "hard": hard}

# --- HELPER: DYNAMIC SKILL QUESTION GENERATOR ---
def generate_skill_questions(skills_list):
    questions = []
    if not skills_list:
        skills_list = ["Problem Solving", "Technical Communication", "Project Execution"]
        
    for skill in skills_list[:3]:
        s = skill.strip()
        if not s:
            continue
        questions.append(f"How have you applied your knowledge of '{s}' in a real-world project or practical scenario?")
        questions.append(f"What are the best practices, common pitfall challenges, or advanced features associated with '{s}'?")
        
    if len(questions) < 3:
        questions.append("Describe a situation where you had to learn a brand-new skill under tight timeline pressure.")
    return questions

# --- EVALUATION ENGINE ---

def evaluate_speech_intro(transcript, time_taken_seconds):
    word_count = len(transcript.split())
    if word_count == 0:
        return {
            "score": 0,
            "wpm": 0,
            "clarity": "No response detected",
            "feedback": "No speech audio or text was captured. Please speak clearly into your microphone.",
            "strengths": ["None"],
            "mistakes": ["Silent or uncaptured voice response."],
            "suggestions": ["Ensure microphone permissions are granted and speak out loud."],
            "model_answer": "Hello! I am a passionate professional with background in software development/engineering. I specialize in building robust applications, solving complex problems, and collaborating effectively in team environments."
        }
        
    duration_min = max(time_taken_seconds / 60.0, 0.15) # min 9 seconds threshold
    wpm = round(word_count / duration_min, 1)
    
    score = 5
    strengths = []
    mistakes = []
    suggestions = []
    
    # Pace Check
    if 110 <= wpm <= 160:
        score += 3
        strengths.append(f"Ideal speaking speed ({wpm} WPM). You sound confident and easy to understand.")
    elif 80 <= wpm < 110:
        score += 2
        strengths.append(f"Clear pacing ({wpm} WPM), though slightly deliberate.")
        suggestions.append("You can slightly increase your pace to project higher energy.")
    elif wpm > 160:
        score += 1
        mistakes.append(f"Fast speaking speed ({wpm} WPM).")
        suggestions.append("Slow down slightly and pause at punctuation points to boost clarity.")
    else:
        score += 1
        mistakes.append(f"Slower speaking pace ({wpm} WPM) with noticeable pauses.")
        suggestions.append("Practice your elevator pitch so you can deliver it fluently without hesitation.")
        
    # Depth check
    if word_count >= 40:
        score += 2
        strengths.append("Comprehensive self-introduction covering background and interests.")
    elif word_count >= 20:
        score += 1
        suggestions.append("Add 1-2 more sentences highlighting key achievements or career goals.")
    else:
        mistakes.append("Very brief introduction.")
        suggestions.append("Include your field of study, key projects, core skills, and why you are excited about this target role.")

    final_score = min(score, 10)
    
    model_answer = (
        "Hello! I hold a background in Computer Science / Engineering with dedicated focus on modern technology solutions. "
        "Over the past few years, I have built practical experience in designing scalable software, analyzing data, and collaborating "
        "in cross-functional teams. I excel at problem-solving, continuous learning, and driving impactful project outcomes. "
        "I am eager to apply my technical background and communication skills to excel in this role."
    )
    
    return {
        "score": final_score,
        "wpm": wpm,
        "clarity": "High" if final_score >= 8 else ("Moderate" if final_score >= 5 else "Low"),
        "feedback": f"Delivered {word_count} words at ~{wpm} WPM. Overall presentation score: {final_score}/10.",
        "strengths": strengths if strengths else ["Attempted voice self-introduction."],
        "mistakes": mistakes if mistakes else ["Minor vocal pauses."],
        "suggestions": suggestions if suggestions else ["Maintain steady pacing and clear articulation."],
        "model_answer": model_answer
    }

def evaluate_technical_or_hr_answer(question, answer, role="", q_type="Role"):
    word_count = len(answer.split())
    
    if word_count == 0:
        return {
            "score": 0,
            "feedback": "No answer was submitted.",
            "strengths": [],
            "mistakes": ["Empty answer provided."],
            "suggestions": ["Always attempt to answer every question using what you know or structured reasoning."],
            "model_answer": "A comprehensive answer should state the core definition, explain key mechanisms or components, provide a real-world example, and highlight best practices or trade-offs."
        }
        
    score = 0
    strengths = []
    mistakes = []
    suggestions = []
    
    # 1. Depth & Length (0 - 3 points)
    if word_count >= 45:
        score += 3
        strengths.append("Detailed and comprehensive explanation with good depth.")
    elif word_count >= 25:
        score += 2
        strengths.append("Good answer length covering fundamental points.")
        suggestions.append("Elaborate further with specific project context to maximize points.")
    elif word_count >= 10:
        score += 1
        mistakes.append("Answer is somewhat brief.")
        suggestions.append("Structure your answer with at least 3-4 sentences detailing core concepts and steps.")
    else:
        score += 0
        mistakes.append("Answer is too short and lacks detail.")
        suggestions.append("Avoid one-line answers. Explain the 'what', 'how', and 'why'.")
        
    # 2. Keyword & Domain Concept Coverage (0 - 4 points)
    keywords = [
        "example", "process", "system", "method", "data", "architecture", "framework", 
        "result", "experience", "benefit", "challenge", "solution", "performance", 
        "optimization", "security", "design", "workflow", "metric", "code", "implementation",
        "strategy", "testing", "scale", "tool", "standard", "analysis", "logic"
    ]
    
    matched = [kw for kw in keywords if kw in answer.lower()]
    if len(matched) >= 5:
        score += 4
        strengths.append("Rich usage of industry terminology and analytical concepts.")
    elif len(matched) >= 3:
        score += 3
        strengths.append("Included relevant technical and operational vocabulary.")
    elif len(matched) >= 1:
        score += 2
        suggestions.append("Incorporate more industry-standard technical terms into your explanation.")
    else:
        score += 1
        mistakes.append("Lacks specific technical keywords or domain terminology.")
        suggestions.append("Use explicit technical terms, framework names, or tool terminology related to the topic.")
        
    # 3. Examples & Real-world context (0 - 3 points)
    example_indicators = ["example", "for instance", "such as", "in my project", "built", "implemented", "faced", "case", "achieved", "using"]
    has_example = any(ind in answer.lower() for ind in example_indicators)
    
    if has_example:
        score += 3
        strengths.append("Good inclusion of practical examples or project context.")
    else:
        score += 1
        mistakes.append("No real-world example or practical scenario provided.")
        suggestions.append("Illustrate your explanation with a concrete real-world example or past project experience.")

    final_score = min(score, 10)
    
    # Generate dynamic model answer
    model_answer = generate_ideal_model_answer(question, role)
    
    return {
        "score": final_score,
        "feedback": f"Scored {final_score}/10 based on depth, terminology, and structural clarity.",
        "strengths": strengths,
        "mistakes": mistakes if mistakes else ["None observed."],
        "suggestions": suggestions if suggestions else ["Maintain this high level of clarity in future technical discussions."],
        "model_answer": model_answer
    }

def generate_ideal_model_answer(question, role):
    q_lower = question.lower()
    
    if "list" in q_lower and "tuple" in q_lower:
        return ("Lists are mutable (modifiable) ordered collections defined with square brackets `[]`, whereas tuples are immutable "
                "(read-only) sequences defined with parentheses `()`. Use tuples for fixed data structures to gain slight memory and performance benefits "
                "and ensure data integrity; use lists when elements require dynamic insertion, deletion, or sorting.")
    elif "decorator" in q_lower:
        return ("A decorator in Python is a design pattern used to extend or modify the behavior of a function or class without altering its source code. "
                "It takes a function as an argument, wraps it with extra logic (such as logging, timing, authentication checks, or caching), and returns the wrapper function.")
    elif "dom" in q_lower:
        return ("The Document Object Model (DOM) is a programming interface representing an HTML document as a hierarchical tree of nodes. "
                "JavaScript interacts with the DOM using APIs like `document.querySelector()` or `addEventListener()` to dynamically update content, respond to user events, and modify element styles.")
    elif "join" in q_lower:
        return ("SQL JOINs combine rows from two or more tables based on a related column. INNER JOIN returns matching records in both tables; LEFT JOIN returns all records from the left table and matched records from the right; RIGHT JOIN does the reverse; FULL OUTER JOIN returns all records when there is a match in either left or right table.")
    elif "weakness" in q_lower:
        return ("When discussing weaknesses, select a genuine professional area of growth that is not critical to core duties, explain the steps you are actively taking to overcome it (e.g. taking courses or establishing daily checklists), and highlight measurable progress achieved.")
    elif "strength" in q_lower:
        return ("Structure your response using 2-3 specific strengths relevant to the role (e.g., analytical problem-solving, clear technical communication, adaptability). Support each strength with a brief example showing how it delivered tangible team or project impact.")
    elif "challenge" in q_lower:
        return ("Use the STAR method (Situation, Task, Action, Result). Define the problem context clearly, outline your specific ownership role, explain the logical actions and collaboration strategy you executed, and summarize the positive outcome with quantifiable metrics if possible.")
    else:
        return (f"An ideal response for '{question}' should begin with a direct definition or clear thesis, explain the step-by-step logic or architecture behind it, "
                f"cite a concrete project example where you applied this approach, and conclude with the business/technical benefits achieved.")

# --- ROUTES ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Invalid email or password. Please try again.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not email or not password:
            flash('Please fill in all fields.', 'warning')
            return redirect(url_for('register'))
            
        if User.query.filter_by(email=email).first():
            flash('This email is already registered. Please login.', 'warning')
            return redirect(url_for('register'))
            
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, email=email, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/')
@app.route('/home')
@login_required
def home():
    standard_roles = [
        "Python Developer",
        "Web Developer",
        "Data Analyst",
        "Business Analyst",
        "Mechanical Engineer",
        "Marketing Executive",
        "Other"
    ]
    
    # Get user past interview history
    past_history = InterviewHistory.query.filter_by(user_id=current_user.id).order_by(InterviewHistory.id.desc()).all()
    
    return render_template('home.html', user=current_user, roles=standard_roles, past_history=past_history)

@app.route('/start', methods=['POST'])
@login_required
def start():
    full_name = request.form.get('full_name', current_user.username).strip()
    course = request.form.get('course', 'General').strip()
    
    target_role_select = request.form.get('target_role', 'Python Developer').strip()
    custom_role = request.form.get('custom_role', '').strip()
    
    if target_role_select == 'Other' and custom_role:
        target_role = custom_role
    else:
        target_role = target_role_select
        
    interested_area = request.form.get('interested_area', 'IT / Software').strip()
    skills_raw = request.form.get('skills', '').strip()
    skills_list = [s.strip() for s in skills_raw.split(',') if s.strip()]
    
    # Question pool generation
    if target_role in ROLE_QUESTIONS:
        role_bank = ROLE_QUESTIONS[target_role]
    else:
        role_bank = generate_custom_role_questions(target_role)
        
    skill_questions = generate_skill_questions(skills_list)
    
    session['profile'] = {
        "full_name": full_name,
        "course": course,
        "target_role": target_role,
        "interested_area": interested_area,
        "skills": skills_raw
    }
    
    session['question_banks'] = {
        "hr": HR_QUESTIONS,
        "role": role_bank,
        "skill": skill_questions
    }
    
    # Plan exactly 7 questions:
    # 1: Voice Intro (Mandatory)
    # 2-3: HR (Easy/Medium/Hard adaptively)
    # 4-5: Role Questions (Adaptive difficulty)
    # 6-7: Skill Questions (Adaptive/Specific)
    session['question_sequence'] = [
        {"type": "intro", "category": "Self Introduction", "difficulty": "standard"},
        {"type": "hr", "category": "HR & Behavioral", "difficulty": "easy"},
        {"type": "hr", "category": "HR & Behavioral", "difficulty": "medium"},
        {"type": "role", "category": f"Role: {target_role}", "difficulty": "easy"},
        {"type": "role", "category": f"Role: {target_role}", "difficulty": "medium"},
        {"type": "skill", "category": "Skill Assessment", "difficulty": "medium"},
        {"type": "skill", "category": "Skill & Problem Solving", "difficulty": "hard"}
    ]
    
    session['current_step'] = 0
    session['results'] = []
    session['last_score'] = 5 # Neutral starting difficulty state
    session.modified = True
    
    return redirect(url_for('interview'))

@app.route('/interview')
@login_required
def interview():
    if 'question_sequence' not in session:
        return redirect(url_for('home'))
        
    return render_template('interview.html', profile=session.get('profile', {}))

@app.route('/get_next_question', methods=['GET'])
@login_required
def get_next_question():
    step = session.get('current_step', 0)
    seq = session.get('question_sequence', [])
    
    if step >= len(seq):
        return jsonify({"finished": True})
        
    current_q_meta = seq[step]
    q_type = current_q_meta['type']
    last_score = session.get('last_score', 5)
    banks = session.get('question_banks', {})
    
    # Determine adaptive difficulty
    if step == 0:
        tier = "standard"
        diff_badge = "🎙️ mandatory self intro"
    else:
        if last_score >= 8:
            tier = "hard"
            diff_badge = "🔥 Level Up: Advanced Question"
        elif last_score < 5:
            tier = "easy"
            diff_badge = "🌱 Foundation Level Question"
        else:
            tier = "medium"
            diff_badge = "🎯 Standard Level Question"
            
    question_text = ""
    follow_up_note = ""
    
    # Check if follow-up is triggered from previous answer
    results = session.get('results', [])
    if results and len(results) > 0:
        prev_ans = results[-1].get('answer', '').lower()
        if "python" in prev_ans and q_type == 'role':
            follow_up_note = "⚡ Follow-up based on your previous answer mentioning Python:"
        elif "sql" in prev_ans or "database" in prev_ans:
            follow_up_note = "⚡ Follow-up based on your database mention:"

    if q_type == 'intro':
        question_text = "Tell me about yourself, your background, and why you are excited about this target role. (Please speak clearly using your microphone)"
    elif q_type == 'hr':
        hr_pool = banks.get('hr', {}).get(tier, HR_QUESTIONS['medium'])
        question_text = random.choice(hr_pool)
    elif q_type == 'role':
        role_pool = banks.get('role', {}).get(tier, ROLE_QUESTIONS["Python Developer"]['medium'])
        question_text = random.choice(role_pool)
    elif q_type == 'skill':
        skill_pool = banks.get('skill', [])
        if skill_pool:
            q_idx = (step - 5) % len(skill_pool)
            question_text = skill_pool[q_idx]
        else:
            question_text = "Describe a challenging technical skill you recently mastered and how you applied it."

    return jsonify({
        "finished": False,
        "question": question_text,
        "q_type": q_type,
        "is_intro": (q_type == 'intro'),
        "category": current_q_meta['category'],
        "difficulty_badge": diff_badge,
        "follow_up_note": follow_up_note,
        "step_number": step + 1,
        "total_steps": len(seq)
    })

@app.route('/submit_single_answer', methods=['POST'])
@login_required
def submit_single_answer():
    data = request.json or {}
    question = data.get('question', '')
    answer = data.get('answer', '').strip()
    is_intro = data.get('is_intro', False)
    time_taken = data.get('time_taken', 0) # in seconds
    
    profile = session.get('profile', {})
    target_role = profile.get('target_role', 'General')
    
    if is_intro:
        evaluation = evaluate_speech_intro(answer, time_taken)
        q_category = "Communication / Self Intro"
    else:
        evaluation = evaluate_technical_or_hr_answer(question, answer, role=target_role)
        q_category = "Technical / Role Assessment" if "Role" in question or "skill" in question else "HR / Behavioral"

    result_entry = {
        "question": question,
        "answer": answer if answer else "(No answer provided)",
        "score": evaluation["score"],
        "category": q_category,
        "feedback": evaluation.get("feedback", ""),
        "strengths": evaluation.get("strengths", []),
        "mistakes": evaluation.get("mistakes", []),
        "suggestions": evaluation.get("suggestions", []),
        "model_answer": evaluation.get("model_answer", "")
    }
    
    results = session.get('results', [])
    results.append(result_entry)
    session['results'] = results
    session['last_score'] = evaluation["score"]
    session['current_step'] = session.get('current_step', 0) + 1
    session.modified = True
    
    return jsonify({
        "success": True,
        "score": evaluation["score"],
        "feedback": evaluation.get("feedback", "")
    })

@app.route('/finish_interview', methods=['POST'])
@login_required
def finish_interview():
    import datetime
    results = session.get('results', [])
    profile = session.get('profile', {})
    
    if not results:
        return jsonify({"success": False, "redirect": url_for('home')})
        
    total_score = sum(r['score'] for r in results)
    avg_score = round(total_score / len(results), 2)
    
    # Category calculations
    comm_score = results[0]['score'] if len(results) > 0 else 0
    
    hr_scores = [r['score'] for r in results if 'HR' in r['category']]
    hr_avg = round(sum(hr_scores) / len(hr_scores), 2) if hr_scores else comm_score
    
    tech_scores = [r['score'] for r in results if 'Technical' in r['category'] or 'Skill' in r['category']]
    tech_avg = round(sum(tech_scores) / len(tech_scores), 2) if tech_scores else avg_score
    
    if avg_score >= 8.0:
        rating = "Excellent"
    elif avg_score >= 5.0:
        rating = "Good"
    else:
        rating = "Needs Improvement"
        
    # Build history entry
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    
    history_entry = InterviewHistory(
        user_id=current_user.id,
        timestamp=now_str,
        full_name=profile.get('full_name', current_user.username),
        course=profile.get('course', ''),
        target_role=profile.get('target_role', 'General'),
        interested_area=profile.get('interested_area', 'IT'),
        skills=profile.get('skills', ''),
        total_score=total_score,
        average_score=avg_score,
        tech_score=tech_avg,
        comm_score=comm_score,
        hr_score=hr_avg,
        overall_rating=rating,
        results_json=json.dumps(results)
    )
    
    db.session.add(history_entry)
    db.session.commit()
    
    session['latest_history_id'] = history_entry.id
    session.modified = True
    
    return jsonify({"success": True, "redirect": url_for('result')})

@app.route('/result')
@app.route('/result/<int:history_id>')
@login_required
def result(history_id=None):
    if history_id:
        record = InterviewHistory.query.get_or_404(history_id)
        if record.user_id != current_user.id:
            flash("Unauthorized access to report.", "danger")
            return redirect(url_for('home'))
    else:
        latest_id = session.get('latest_history_id')
        if latest_id:
            record = InterviewHistory.query.get(latest_id)
        else:
            record = InterviewHistory.query.filter_by(user_id=current_user.id).order_by(InterviewHistory.id.desc()).first()
            
    if not record:
        flash("No interview report found.", "warning")
        return redirect(url_for('home'))
        
    results_list = json.loads(record.results_json) if record.results_json else []
    
    # Collect all strengths, mistakes, and suggestions
    all_strengths = []
    all_mistakes = []
    all_suggestions = []
    
    for r in results_list:
        all_strengths.extend(r.get('strengths', []))
        all_mistakes.extend(r.get('mistakes', []))
        all_suggestions.extend(r.get('suggestions', []))
        
    # De-duplicate
    unique_strengths = list(dict.fromkeys(all_strengths))[:4]
    unique_mistakes = list(dict.fromkeys([m for m in all_mistakes if m != "None observed."]))[:4]
    unique_suggestions = list(dict.fromkeys(all_suggestions))[:4]
    
    return render_template(
        'result.html',
        record=record,
        results=results_list,
        strengths=unique_strengths,
        mistakes=unique_mistakes if unique_mistakes else ["No major mistakes observed."],
        suggestions=unique_suggestions
    )

if __name__ == '__main__':
    app.run(debug=True, port=5000)
