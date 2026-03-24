from flask import Flask, render_template, request, redirect, url_for, session, send_file
import os

from config import UPLOAD_FOLDER, SECRET_KEY, ALLOWED_EXTENSIONS
from models import init_db, insert_resume, insert_evaluation
from services.nlp_engine import evaluate_resume
from services.nlp_engine import skills_df

from services.utils import extract_resume_text  # we will define this cleanly

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = SECRET_KEY

# Initialize DB
init_db()


# -----------------------------
# Helper Function
# -----------------------------

def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# -----------------------------
# Route 1 – Upload Page
# -----------------------------

@app.route('/', methods=['GET', 'POST'])
def upload_resume():

    if request.method == 'POST':

        if 'resume' not in request.files:
            return "No file uploaded"

        file = request.files['resume']

        if file.filename == '':
            return "No selected file"

        if file and allowed_file(file.filename):

            file_path = os.path.join(
                app.config['UPLOAD_FOLDER'],
                file.filename
            )

            file.save(file_path)

            # Extract resume text
            resume_text = extract_resume_text(file_path)

            # Save resume to DB
            resume_id = insert_resume(file.filename, resume_text)

            # Predict recommended domain using highest semantic match
            from services.nlp_engine import recommend_domain

            recommended_domain = recommend_domain(resume_text)
            print("--------------------------------------------------")
            print("Recommended Domain:", recommended_domain)
            print("Type:", type(recommended_domain))
            print("--------------------------------------------------")
            return redirect(url_for(
                'select_domain',
                resume_id=resume_id,
                recommended=recommended_domain
            ))

    return render_template('upload.html')


# -----------------------------
# Route 2 – Select Domain Page
# -----------------------------

@app.route('/select/<int:resume_id>', methods=['GET', 'POST'])
def select_domain(resume_id):

    from services.nlp_engine import skills_df

    domains = sorted(skills_df['Skill_category'].unique().tolist())

    recommended = request.args.get('recommended')

    if request.method == 'POST':
        selected_domain = request.form['domain']

        return redirect(url_for(
            'result',
            resume_id=resume_id,
            domain=selected_domain
        ))

    return render_template(
        'select_domain.html',
        domains=domains,
        resume_id=resume_id,
        recommended=recommended
    )


# -----------------------------
# Route 3 – Result Page
# -----------------------------

@app.route('/result/<int:resume_id>/<domain>')
def result(resume_id, domain):

    # Get resume text from DB
    from models import get_connection
    conn = get_connection()
    resume = conn.execute(
        "SELECT * FROM resumes WHERE id = ?",
        (resume_id,)
    ).fetchone()
    conn.close()

    resume_text = resume['extracted_text']

    # Evaluate using NLP engine
    result_data = evaluate_resume(resume_text, domain)

    # -----------------------------
    # STORE RESULTS IN SESSION
    # -----------------------------

    session['domain'] = domain
    session['semantic_score'] = result_data['semantic_score']
    session['keyword_score'] = result_data['keyword_score']
    session['hybrid_score'] = result_data['hybrid_score']
    session['decision'] = result_data['decision']
    session['confidence'] = result_data['confidence']
    session['matched_skills'] = result_data['matched_skills']
    session['missing_skills'] = result_data['missing_skills']

    # Save evaluation to DB
    insert_evaluation(
        resume_id,
        domain,
        result_data['semantic_score'],
        result_data['keyword_score'],
        result_data['hybrid_score'],
        result_data['decision'],
        result_data['confidence']
    )

    return render_template(
        'result.html',
        domain=domain,
        semantic_score=result_data['semantic_score'],
        keyword_score=result_data['keyword_score'],
        hybrid_score=result_data['hybrid_score'],
        decision=result_data['decision'],
        confidence=result_data['confidence'],
        matched_skills=result_data['matched_skills'],
        missing_skills=result_data['missing_skills']
    )


from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

@app.route("/download-report")
def download_report():

    buffer = io.BytesIO()

    p = canvas.Canvas(buffer, pagesize=letter)

    width, height = letter

    # Title
    p.setFont("Helvetica-Bold", 20)
    p.drawCentredString(width/2, 750, "AI Resume Evaluation Report")

    # Divider line
    p.line(50, 735, 550, 735)

    # Basic Info
    p.setFont("Helvetica", 12)

    p.drawString(50, 700, f"Selected Domain: {session['domain']}")
    p.drawString(50, 675, f"Confidence Level: {session['confidence']}")

    # Scores Section
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, 640, "Evaluation Scores")

    p.setFont("Helvetica", 12)
    p.drawString(70, 615, f"Semantic Score: {session['semantic_score']}")
    p.drawString(70, 595, f"Keyword Score: {session['keyword_score']}")
    p.drawString(70, 575, f"Hybrid Score: {session['hybrid_score']}%")

    score = float(session['hybrid_score'])

    if score < 40:
        decision_text = "Low Match"
    elif score < 70:
        decision_text = "Moderate Match"
    else:
        decision_text = "Strong Match"

    p.drawString(250, 575, decision_text)

    # -------- Score Progress Bar --------

    score = float(session['hybrid_score'])

    bar_width = 300
    bar_height = 15

    x_start = 70
    y_start = 550

    # background bar
    p.setFillColorRGB(0.8,0.8,0.8)
    p.rect(x_start, y_start, bar_width, bar_height, fill=1)

    p.setFillColorRGB(0,0,0)
    p.setFont("Helvetica-Bold", 10)
    p.drawCentredString(x_start + bar_width/2, y_start + 4, f"{score}%")
   
    # filled bar based on score
    fill_width = bar_width * (score / 100)

    # color based on score
    if score < 40:
        p.setFillColorRGB(0.9,0.2,0.2)  # red
    elif score < 70:
        p.setFillColorRGB(0.95,0.7,0.1)  # yellow
    else:
        p.setFillColorRGB(0.2,0.8,0.3)  # green

    p.rect(x_start, y_start, fill_width, bar_height, fill=1)

    #Reset text color to black
    p.setFillColorRGB(0,0,0)
    # Matched Skills
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, 510, "Matched Skills")

    x = 50
    y = 480
    p.setFont("Helvetica", 12)

    for skill in session['matched_skills']:

        text_width = p.stringWidth (skill, "Helvetica", 10)
        box_width = text_width + 20

        p.setFillColorRGB(0.9,0.9,0.9)
        p.roundRect(x,y,box_width, 20, 5, fill=1)

        p.setFillColorRGB(0,0,0)
        p.setFont("Helvetica", 10)
        p.drawString(x+10, y+6, skill)

        x += box_width + 10

        if x>260:
            x=50
            y-=30

    #Missing Skills
    p.setFillColorRGB(0,0,0)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50,450, "Missing Skills")

    x2 = 50
    y2 = 420

    for skill in session['missing_skills']:
        text_width = p.stringWidth(skill, "Helvetica", 10)
        box_width = text_width + 20

        p.setFillColorRGB(0.9,0.9,0.9)
        p.roundRect(x2, y2, box_width, 20,5, fill = 1)

        p.setFillColorRGB(0,0,0)
        p.setFont("Helvetica", 10)
        p.drawString(x2+10, y2+6, skill)

        x2 += box_width +10

        if x2 > 500:
            x2 = 50
            y2 -= 30
    summary_y = y2 - 40
    box_y = summary_y - 90

    p.setFillColorRGB(0.93, 0.93, 0.93)   # light grey
    p.roundRect(45, box_y, 510, 80, 6, fill=1, stroke=0)

    p.setFillColorRGB(0,0,0)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, summary_y, "Evaluation Summary")

    # Explanation section
    p.setFont("Helvetica-Bold", 14)
    
    summary_text = (
        "This evaluation is based on a hybrid scoring system that "
        "combines semantic similarity and keyword matching between "
        "the resume content and domain skill requirements."
    )

    from textwrap import wrap

    wrapped_summary = wrap(summary_text, 95)

    text = p.beginText(55, summary_y - 30)
    text.setFont("Helvetica", 11)
    text.setLeading(16)

    for line in wrapped_summary:
        text.textLine(line)

    p.drawText(text)

    # Footer
    p.setFont("Helvetica-Oblique", 9)
    p.drawCentredString(width/2, 50, "Generated by AI Resume Screening System")

    p.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=False,
        download_name="AI_Resume_Evaluation_Report.pdf",
        mimetype="application/pdf"
    )

# -----------------------------

if __name__ == '__main__':
    app.run(debug=True)