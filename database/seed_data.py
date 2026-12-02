"""Database initialization and seeding script for the Smart College FAQ Chatbot.

NOTE: All FAQ records below are clearly marked SAMPLE college data created for
demonstration and testing. Replace them with verified institutional policies
before production deployment.
"""

import getpass
import os
import sys
from pathlib import Path

from flask_bcrypt import Bcrypt
from mysql.connector import Error as MySQLError

from config import Config
from database.db_connection import (
    count_admins,
    count_faqs,
    create_admin,
    get_connection,
)

# Clearly marked sample dataset (108 FAQs across 12 categories)
SAMPLE_FAQS: list[dict[str, str]] = [
    # --- Admissions (10) ---
    {
        "category": "Admissions",
        "question": "How can I apply for admission?",
        "answer": "[Sample College Info] You can apply online through the college admissions portal by registering with your email, filling out the application form, uploading academic transcripts, and paying the application fee.",
    },
    {
        "category": "Admissions",
        "question": "What are the eligibility criteria for undergraduate admission?",
        "answer": "[Sample College Info] Candidates must have passed 10+2 (or equivalent) from a recognized board with a minimum aggregate of 50% marks in relevant subjects.",
    },
    {
        "category": "Admissions",
        "question": "What documents are required during admission?",
        "answer": "[Sample College Info] Required documents include 10th and 12th mark sheets, transfer certificate, migration certificate, passport-size photographs, government ID proof, and category certificate if applicable.",
    },
    {
        "category": "Admissions",
        "question": "Is there an entrance exam for admission?",
        "answer": "[Sample College Info] Engineering and management programs accept national/state entrance scores or the Sample College Entrance Test (SCET), while several undergraduate programs offer merit-based admission.",
    },
    {
        "category": "Admissions",
        "question": "When do college admissions open?",
        "answer": "[Sample College Info] Online applications generally open in March each year for the August academic intake, with merit lists published in June and July.",
    },
    {
        "category": "Admissions",
        "question": "What is the last date to submit the admission form?",
        "answer": "[Sample College Info] The regular application deadline is June 15, subject to seat availability and late-round counseling schedules posted on the admissions portal.",
    },
    {
        "category": "Admissions",
        "question": "Can I apply for lateral entry into the second year?",
        "answer": "[Sample College Info] Yes, diploma holders in engineering with at least 50% aggregate marks may apply for lateral entry directly into the third semester.",
    },
    {
        "category": "Admissions",
        "question": "How can I check my admission application status?",
        "answer": "[Sample College Info] Log in to the Admissions Portal with your application ID and registered email to view verification, counseling, and seat allotment updates.",
    },
    {
        "category": "Admissions",
        "question": "Does the college offer management quota or NRI admissions?",
        "answer": "[Sample College Info] A limited percentage of seats are earmarked under institutional and NRI categories in accordance with state regulatory guidelines.",
    },
    {
        "category": "Admissions",
        "question": "What is the admission cancellation and refund policy?",
        "answer": "[Sample College Info] Admission withdrawal requests submitted before classes begin are processed as per standard UGC refund norms after deducting the nominal processing charge.",
    },
    # --- Courses (10) ---
    {
        "category": "Courses",
        "question": "What courses are available?",
        "answer": "[Sample College Info] The college offers undergraduate and postgraduate programs including B.Tech (CSE, ECE, Mechanical, Civil), BCA, BBA, B.Com, B.Sc Data Science, M.Tech, MCA, and MBA.",
    },
    {
        "category": "Courses",
        "question": "What undergraduate engineering branches are offered?",
        "answer": "[Sample College Info] Undergraduate B.Tech specializations include Computer Science and Engineering, Artificial Intelligence & Data Science, Electronics & Communication, Mechanical Engineering, and Civil Engineering.",
    },
    {
        "category": "Courses",
        "question": "Are postgraduate courses offered at the college?",
        "answer": "[Sample College Info] Yes, postgraduate programs include M.Tech in Computer Science, MCA (2 years), MBA with Dual Specialization, and M.Sc in Applied Mathematics.",
    },
    {
        "category": "Courses",
        "question": "What is the duration of the B.Tech program?",
        "answer": "[Sample College Info] The B.Tech degree is a four-year full-time program divided into eight semesters, including a final-year capstone project.",
    },
    {
        "category": "Courses",
        "question": "Does the college offer AI and Machine Learning courses?",
        "answer": "[Sample College Info] Yes, the Computer Science department offers a dedicated B.Tech track in AI & Data Science as well as elective modules in Machine Learning and NLP.",
    },
    {
        "category": "Courses",
        "question": "Can students choose minor specializations or open electives?",
        "answer": "[Sample College Info] Under the Choice Based Credit System (CBCS), students can select interdisciplinary open electives and minor tracks starting from the fifth semester.",
    },
    {
        "category": "Courses",
        "question": "Is the college curriculum updated for industry needs?",
        "answer": "[Sample College Info] Yes, the Board of Studies reviews syllabi annually with industry advisors to include cloud computing, cybersecurity, full-stack development, and data analytics.",
    },
    {
        "category": "Courses",
        "question": "Are value-added certification courses provided on campus?",
        "answer": "[Sample College Info] Departments conduct semester-break workshops and certification bootcamps in Python, Java, AWS Cloud, Embedded Systems, and Financial Modeling.",
    },
    {
        "category": "Courses",
        "question": "What is the medium of instruction for all courses?",
        "answer": "[Sample College Info] English is the primary medium of instruction, examinations, and project documentation across all academic departments.",
    },
    {
        "category": "Courses",
        "question": "Are Ph.D. or research programs available?",
        "answer": "[Sample College Info] Full-time and part-time doctoral research programs are offered in Computer Science, Electronics, Mechanical Engineering, and Management.",
    },
    # --- Fees (9) ---
    {
        "category": "Fees",
        "question": "What is the fee structure?",
        "answer": "[Sample College Info] Sample annual tuition fees range from INR 75,000 for BBA/BCA to INR 1,35,000 for B.Tech and INR 1,50,000 for MBA, excluding optional hostel and transport charges.",
    },
    {
        "category": "Fees",
        "question": "How can I pay my semester fees?",
        "answer": "[Sample College Info] Fees can be paid online through the Student Portal using UPI, net banking, debit/credit cards, or via demand draft at the Accounts Office.",
    },
    {
        "category": "Fees",
        "question": "Can tuition fees be paid in installments?",
        "answer": "[Sample College Info] Students may pay fees semester-wise; installment plans are available upon prior approval from the Finance Officer for genuine financial hardship.",
    },
    {
        "category": "Fees",
        "question": "Is there any caution deposit required at admission?",
        "answer": "[Sample College Info] A one-time refundable caution deposit of INR 5,000 is collected at admission and refunded upon graduation or clearance.",
    },
    {
        "category": "Fees",
        "question": "What is the late fee penalty after the due date?",
        "answer": "[Sample College Info] A late payment fine of INR 100 per week applies after the notified fee deadline unless an official extension has been granted.",
    },
    {
        "category": "Fees",
        "question": "Are examination fees included in the tuition fee?",
        "answer": "[Sample College Info] End-semester examination registration requires a separate nominal exam fee of INR 1,500 per semester paid before hall ticket release.",
    },
    {
        "category": "Fees",
        "question": "Where can I download my fee payment receipt?",
        "answer": "[Sample College Info] Official digital fee receipts are immediately available under the 'Payments & Receipts' tab in the Student ERP portal.",
    },
    {
        "category": "Fees",
        "question": "Does the college assist with education loans?",
        "answer": "[Sample College Info] Yes, the Admissions and Accounts Office provides bonafide certificates and fee structure letters required for nationalized bank education loans.",
    },
    {
        "category": "Fees",
        "question": "Is the library or laboratory fee charged separately?",
        "answer": "[Sample College Info] Standard library access and academic laboratory usage are covered within the annual academic and development fee.",
    },
    # --- Examinations (9) ---
    {
        "category": "Examinations",
        "question": "How are semester examinations conducted?",
        "answer": "[Sample College Info] Each semester includes two internal continuous assessments (30% weightage) and one end-semester university/college examination (70% weightage).",
    },
    {
        "category": "Examinations",
        "question": "What is the minimum attendance required to appear for exams?",
        "answer": "[Sample College Info] Students must maintain at least 75% attendance in each subject to be eligible for end-semester examinations, with up to 10% medical condonation allowed on valid proof.",
    },
    {
        "category": "Examinations",
        "question": "When are exam timetables and hall tickets released?",
        "answer": "[Sample College Info] Exam schedules are published three weeks prior to exams, and hall tickets become downloadable one week before the first paper.",
    },
    {
        "category": "Examinations",
        "question": "What is the grading system used by the college?",
        "answer": "[Sample College Info] The college follows a 10-point CGPA grading scale ranging from O (10 grade points) to F (Fail), with minimum passing grade P.",
    },
    {
        "category": "Examinations",
        "question": "How can I apply for exam paper revaluation or rechecking?",
        "answer": "[Sample College Info] Students can submit an online revaluation request through the Examination Cell portal within 10 days of result declaration by paying the prescribed per-subject fee.",
    },
    {
        "category": "Examinations",
        "question": "What happens if a student fails or gets a backlog in a subject?",
        "answer": "[Sample College Info] Students with backlogs can register for supplementary examinations held at the end of each semester without losing an academic year.",
    },
    {
        "category": "Examinations",
        "question": "Where can I check my semester exam results?",
        "answer": "[Sample College Info] Provisional grade cards and semester results are published on the Student ERP portal using your roll number and date of birth.",
    },
    {
        "category": "Examinations",
        "question": "How do I obtain an official academic transcript or provisional certificate?",
        "answer": "[Sample College Info] Submit a transcript request form to the Controller of Examinations office along with copies of semester mark sheets; processing takes 5-7 working days.",
    },
    {
        "category": "Examinations",
        "question": "Are makeup exams allowed for students who miss internal tests due to illness?",
        "answer": "[Sample College Info] Yes, students with valid medical hospitalization records or official college representation letters may apply for a re-test through their Head of Department.",
    },
    # --- Placements (9) ---
    {
        "category": "Placements",
        "question": "What are the placement opportunities?",
        "answer": "[Sample College Info] The Training & Placement Cell partners with over 120 software, core engineering, consulting, and analytics recruiters, providing pre-placement training from the sixth semester.",
    },
    {
        "category": "Placements",
        "question": "Which companies visit the campus for recruitment?",
        "answer": "[Sample College Info] Sample campus recruiters include IT services firms, product startups, fintech companies, core manufacturing firms, and consulting organizations.",
    },
    {
        "category": "Placements",
        "question": "Does the college provide placement training and mock interviews?",
        "answer": "[Sample College Info] Yes, regular aptitude workshops, coding bootcamps, resume reviews, group discussions, and technical mock interviews are conducted by the Placement Cell.",
    },
    {
        "category": "Placements",
        "question": "Are internship opportunities arranged by the college?",
        "answer": "[Sample College Info] Yes, the Industry Relations Cell facilitates summer and final-semester internships with partner tech companies, research labs, and startups.",
    },
    {
        "category": "Placements",
        "question": "What is the minimum CGPA required to sit for campus placements?",
        "answer": "[Sample College Info] Eligibility varies by recruiter, though most companies require a minimum 6.5 CGPA with no active backlogs at the time of recruitment.",
    },
    {
        "category": "Placements",
        "question": "Is there an entrepreneurship or startup incubation cell?",
        "answer": "[Sample College Info] Yes, the Campus Innovation & Incubation Center supports student startups with mentorship, co-working desks, and seed-grant guidance.",
    },
    {
        "category": "Placements",
        "question": "How can students register for campus placement drives?",
        "answer": "[Sample College Info] Final-year students register on the Placement Portal at the start of the seventh semester and upload verified resumes.",
    },
    {
        "category": "Placements",
        "question": "Does the placement cell support higher studies and competitive exams?",
        "answer": "[Sample College Info] Yes, the Career Guidance Cell organizes orientation sessions and guidance seminars for GATE, CAT, GRE, and civil services aspirants.",
    },
    {
        "category": "Placements",
        "question": "Are internships mandatory for graduation?",
        "answer": "[Sample College Info] Most undergraduate engineering and management programs require a 6-to-8 week summer internship or industry project before graduation.",
    },
    # --- Scholarships (8) ---
    {
        "category": "Scholarships",
        "question": "What scholarships are available for students?",
        "answer": "[Sample College Info] Scholarships include Merit Scholarships for top entrance/board scorers, Need-Based Financial Aid, Sports Excellence Waivers, and government post-matric schemes.",
    },
    {
        "category": "Scholarships",
        "question": "How can I apply for a merit scholarship?",
        "answer": "[Sample College Info] Eligible students can submit the Scholarship Application Form at the Student Welfare Office within 30 days of admission along with qualifying mark sheets.",
    },
    {
        "category": "Scholarships",
        "question": "Are government scholarships supported by the college?",
        "answer": "[Sample College Info] Yes, the college facilitates verification for state and central government scholarship portals for SC/ST/OBC, minority, and EWS students.",
    },
    {
        "category": "Scholarships",
        "question": "Does the college offer sibling or alumni fee concessions?",
        "answer": "[Sample College Info] A sample 10% tuition fee concession is available for siblings of currently enrolled students upon verification of records.",
    },
    {
        "category": "Scholarships",
        "question": "Is there a scholarship for sports achievers?",
        "answer": "[Sample College Info] State and national-level medalists are eligible for up to 50% tuition waiver recommended by the Sports Advisory Committee.",
    },
    {
        "category": "Scholarships",
        "question": "What CGPA is needed to renew an academic scholarship?",
        "answer": "[Sample College Info] Merit scholarships are renewed annually provided the student maintains at least 8.0 CGPA with zero disciplinary issues or backlogs.",
    },
    {
        "category": "Scholarships",
        "question": "Are fee waivers available for economically weaker sections?",
        "answer": "[Sample College Info] Yes, students with valid family income certificates below the notified threshold can apply for need-based tuition assistance.",
    },
    {
        "category": "Scholarships",
        "question": "Who should I contact regarding scholarship disbursement delays?",
        "answer": "[Sample College Info] Visit the Scholarship Desk in the Administrative Block (Room 104) or email scholarships@samplecollege.edu with your application number.",
    },
    # --- Hostel (9) ---
    {
        "category": "Hostel",
        "question": "Does the college provide hostel facilities?",
        "answer": "[Sample College Info] Yes, separate on-campus hostels for boys and girls are available with furnished single, twin, and triple-sharing rooms.",
    },
    {
        "category": "Hostel",
        "question": "What amenities are provided in the college hostel?",
        "answer": "[Sample College Info] Hostels include high-speed Wi-Fi, 24/7 power backup, RO drinking water, laundry service, reading rooms, indoor games, and round-the-clock security.",
    },
    {
        "category": "Hostel",
        "question": "What is the annual hostel and mess fee?",
        "answer": "[Sample College Info] Sample hostel accommodation including vegetarian/multi-cuisine mess charges ranges from INR 65,000 to INR 85,000 per year depending on room sharing.",
    },
    {
        "category": "Hostel",
        "question": "How do I apply for hostel accommodation?",
        "answer": "[Sample College Info] Once admission is confirmed, students can apply for a hostel seat online through the Hostel Portal on a first-come, distance-prioritized basis.",
    },
    {
        "category": "Hostel",
        "question": "Is Wi-Fi available inside hostel rooms?",
        "answer": "[Sample College Info] Yes, secured campus Wi-Fi is accessible across all hostel blocks using your individual student network credentials.",
    },
    {
        "category": "Hostel",
        "question": "What are the hostel curfew and gate timings?",
        "answer": "[Sample College Info] Hostel residents are expected to return by 9:30 PM on weekdays and 10:00 PM on weekends unless an approved outpass is logged.",
    },
    {
        "category": "Hostel",
        "question": "Are air-conditioned hostel rooms available?",
        "answer": "[Sample College Info] Limited AC twin-sharing rooms are available in the senior hostel blocks at an additional annual utility fee.",
    },
    {
        "category": "Hostel",
        "question": "How is food quality managed in the hostel mess?",
        "answer": "[Sample College Info] A Student Mess Committee meets monthly with the warden and catering team to review menu variety, nutrition, and kitchen hygiene.",
    },
    {
        "category": "Hostel",
        "question": "Can parents visit students at the hostel?",
        "answer": "[Sample College Info] Parents and authorized guardians may visit during designated visiting hours in the hostel visitor lounge after registering at the security desk.",
    },
    # --- Library (8) ---
    {
        "category": "Library",
        "question": "What are the library timings?",
        "answer": "[Sample College Info] The Central Library operates Monday to Saturday from 8:30 AM to 8:00 PM, with extended hours until 11:00 PM during semester examinations.",
    },
    {
        "category": "Library",
        "question": "How many books can a student borrow from the library?",
        "answer": "[Sample College Info] Undergraduate students can borrow up to 4 books for 14 days, while postgraduate students and research scholars can borrow up to 6 books.",
    },
    {
        "category": "Library",
        "question": "Does the library provide digital journals and e-books?",
        "answer": "[Sample College Info] Yes, the digital library offers remote and on-campus access to IEEE, Springer, ScienceDirect, ACM Digital Library, and e-book collections.",
    },
    {
        "category": "Library",
        "question": "How do I get a library membership card?",
        "answer": "[Sample College Info] Your student smart ID card serves as your library card once activated at the Central Library circulation counter during orientation.",
    },
    {
        "category": "Library",
        "question": "What is the overdue fine for late book returns?",
        "answer": "[Sample College Info] A nominal overdue fine of INR 2 per day per book is charged after the 14-day lending period.",
    },
    {
        "category": "Library",
        "question": "Can students reserve or renew books online?",
        "answer": "[Sample College Info] Yes, students can search the OPAC catalog, check book availability, reserve titles, and renew issued books once via the Library Portal.",
    },
    {
        "category": "Library",
        "question": "Are previous years question papers available in the library?",
        "answer": "[Sample College Info] Past five years of semester question papers and project theses are archived in the Library Institutional Repository.",
    },
    {
        "category": "Library",
        "question": "Is there a quiet reading room or group discussion area in the library?",
        "answer": "[Sample College Info] The second floor houses a silent individual study hall, while the ground floor provides reservable group study pods.",
    },
    # --- Transportation (8) ---
    {
        "category": "Transportation",
        "question": "Does the college provide bus or transport facilities?",
        "answer": "[Sample College Info] Yes, the college operates a fleet of 25 buses covering major city corridors and neighboring suburbs on fixed morning and evening schedules.",
    },
    {
        "category": "Transportation",
        "question": "How can I apply for a college bus pass?",
        "answer": "[Sample College Info] Apply for a semester or annual bus pass at the Transport Office or through the Student Portal by selecting your nearest boarding stop.",
    },
    {
        "category": "Transportation",
        "question": "What is the annual college transport fee?",
        "answer": "[Sample College Info] Sample bus fees range from INR 18,000 to INR 28,000 per year depending on route distance from the campus.",
    },
    {
        "category": "Transportation",
        "question": "Where can I check the college bus routes and timings?",
        "answer": "[Sample College Info] Updated route maps, pickup points, and live GPS bus tracking links are published under the Transport section on the college website.",
    },
    {
        "category": "Transportation",
        "question": "Is student parking available on campus?",
        "answer": "[Sample College Info] Yes, designated two-wheeler and bicycle parking bays are available near the Main Gate for students carrying a valid campus parking sticker.",
    },
    {
        "category": "Transportation",
        "question": "Are late evening buses available for library or lab users?",
        "answer": "[Sample College Info] A shuttle bus operates at 6:30 PM toward the central railway station and city transit hub on regular academic days.",
    },
    {
        "category": "Transportation",
        "question": "How far is the campus from the nearest railway station or metro?",
        "answer": "[Sample College Info] Sample College Campus is approximately 6 km from the Central Metro Hub and 9 km from the Main Railway Station.",
    },
    {
        "category": "Transportation",
        "question": "Can day scholars use the college bus occasionally with a day ticket?",
        "answer": "[Sample College Info] Occasional single-trip vouchers can be purchased from the Transport Counter subject to seat availability on the route.",
    },
    # --- Faculty (8) ---
    {
        "category": "Faculty",
        "question": "How qualified are the faculty members?",
        "answer": "[Sample College Info] Over 70% of senior faculty members hold Ph.D. degrees from premier institutions, supported by industry-experienced professors of practice.",
    },
    {
        "category": "Faculty",
        "question": "What is the student-to-faculty ratio?",
        "answer": "[Sample College Info] The college maintains an average student-to-faculty ratio of 15:1 to ensure personalized academic mentoring and lab guidance.",
    },
    {
        "category": "Faculty",
        "question": "How can students contact professors outside lecture hours?",
        "answer": "[Sample College Info] Every faculty member posts weekly office hours and institutional email addresses on their departmental directory page.",
    },
    {
        "category": "Faculty",
        "question": "Does each student get assigned a faculty mentor?",
        "answer": "[Sample College Info] Yes, under the Faculty Advisor System, each batch of 20 students is assigned a faculty mentor for academic, attendance, and career support.",
    },
    {
        "category": "Faculty",
        "question": "Who is the Head of the Computer Science Department?",
        "answer": "[Sample College Info] Departmental leadership details, including the current Head of Department and faculty profiles, are listed on the Department of CSE web page.",
    },
    {
        "category": "Faculty",
        "question": "Do faculty members guide students in research publications?",
        "answer": "[Sample College Info] Yes, faculty regularly mentor undergraduate and postgraduate students on research papers, patents, and conference presentations.",
    },
    {
        "category": "Faculty",
        "question": "Are guest lectures from industry experts organized?",
        "answer": "[Sample College Info] Departments host bi-weekly technical seminars and alumni talks with software architects, researchers, and corporate leaders.",
    },
    {
        "category": "Faculty",
        "question": "How is teaching feedback collected from students?",
        "answer": "[Sample College Info] Anonymous mid-semester and end-semester course feedback surveys are collected online to continuously improve teaching quality.",
    },
    # --- Events (9) ---
    {
        "category": "Events",
        "question": "What major annual events and fests are held at the college?",
        "answer": "[Sample College Info] Major annual events include Technovanza (Technical Fest), Utsav (Cultural Fest), Annual Sports Meet, and the National Hackathon.",
    },
    {
        "category": "Events",
        "question": "Are there student clubs and technical societies?",
        "answer": "[Sample College Info] Yes, active student clubs include the Coding & AI Club, Robotics Society, IEEE Student Branch, Literary Club, Music & Drama Club, and NSS.",
    },
    {
        "category": "Events",
        "question": "How can students join a college club or society?",
        "answer": "[Sample College Info] Club registrations open during the Student Activities Fair in the first month of the academic year.",
    },
    {
        "category": "Events",
        "question": "Does the college host hackathons and coding competitions?",
        "answer": "[Sample College Info] Yes, the Computer Science Society conducts a 24-hour annual inter-collegiate hackathon and monthly competitive programming contests.",
    },
    {
        "category": "Events",
        "question": "Is there an orientation program for first-year students?",
        "answer": "[Sample College Info] A mandatory one-week Student Induction and Orientation Program introduces freshers to campus facilities, academic rules, and mentors.",
    },
    {
        "category": "Events",
        "question": "When is the annual convocation ceremony held?",
        "answer": "[Sample College Info] Annual Convocation is typically organized between November and January for graduating batches.",
    },
    {
        "category": "Events",
        "question": "Where can I view upcoming college events and academic calendar?",
        "answer": "[Sample College Info] Upcoming seminars, holidays, and cultural events are posted on the Campus Noticeboard and the Events page of the college portal.",
    },
    {
        "category": "Events",
        "question": "Does the college participate in inter-college sports tournaments?",
        "answer": "[Sample College Info] Yes, college teams compete in inter-university cricket, basketball, badminton, athletics, and chess tournaments.",
    },
    {
        "category": "Events",
        "question": "Can students organize workshops or community service drives?",
        "answer": "[Sample College Info] Students may submit event proposals through a faculty club coordinator to the Dean of Student Affairs for venue and budget approval.",
    },
    # --- General information (11) ---
    {
        "category": "General information",
        "question": "Where is the college located?",
        "answer": "[Sample College Info] Sample Institute of Technology & Management is located at Knowledge Park Avenue, Sector 12, Academic City (Sample Address).",
    },
    {
        "category": "General information",
        "question": "What are the college office working hours?",
        "answer": "[Sample College Info] The Administrative Office is open Monday to Friday from 9:00 AM to 5:00 PM, and on Saturdays from 9:00 AM to 1:30 PM (closed on public holidays).",
    },
    {
        "category": "General information",
        "question": "How can I contact the college administration?",
        "answer": "[Sample College Info] You can reach the helpdesk at +91-000-1234567 (sample number) or email info@samplecollege.edu for general inquiries.",
    },
    {
        "category": "General information",
        "question": "Is the college accredited and recognized?",
        "answer": "[Sample College Info] Sample College is modeled as an AICTE-approved, NAAC-accredited institution affiliated with the State Technical University.",
    },
    {
        "category": "General information",
        "question": "What is the academic calendar schedule for the year?",
        "answer": "[Sample College Info] Odd semesters run from August to December and even semesters run from January to May, with summer breaks in June and July.",
    },
    {
        "category": "General information",
        "question": "What medical and healthcare facilities are on campus?",
        "answer": "[Sample College Info] The Campus Health Center has a resident nurse, visiting doctor hours, first-aid support, and tie-ups with a nearby multispecialty hospital.",
    },
    {
        "category": "General information",
        "question": "Is Wi-Fi available across the campus?",
        "answer": "[Sample College Info] Yes, high-speed campus-wide Wi-Fi covers academic buildings, classrooms, labs, the library, and residential hostels.",
    },
    {
        "category": "General information",
        "question": "Are cafeteria and dining options available on campus?",
        "answer": "[Sample College Info] The Student Food Court and Coffee Kiosk operate from 8:00 AM to 7:30 PM serving hygienic snacks, meals, and beverages.",
    },
    {
        "category": "General information",
        "question": "What is the college anti-ragging policy?",
        "answer": "[Sample College Info] The college enforces a strict zero-tolerance anti-ragging policy with a dedicated 24/7 Anti-Ragging Helpline and monitoring committee.",
    },
    {
        "category": "General information",
        "question": "How do I reset my student portal or college email password?",
        "answer": "[Sample College Info] Click 'Forgot Password' on the Student ERP login page or visit the IT Helpdesk in Block B with your student ID card.",
    },
    {
        "category": "General information",
        "question": "Is there a gymnasium and sports complex on campus?",
        "answer": "[Sample College Info] Yes, the campus sports complex features a modern gymnasium, basketball and badminton courts, cricket ground, and indoor table tennis.",
    },
    # --- Additional FAQs to exceed 100 comfortably (total = 108) ---
    {
        "category": "General information",
        "question": "What is the dress code for students on campus?",
        "answer": "[Sample College Info] Students are expected to wear neat smart-casual attire during regular classes, and formal attire or lab coats during workshops, presentations, and laboratory sessions.",
    },
    {
        "category": "General information",
        "question": "How can I apply for a bonafide student certificate?",
        "answer": "[Sample College Info] Submit an online request under 'Certificates' in the Student ERP portal; bonafide certificates are issued within 2 working days.",
    },
    {
        "category": "Admissions",
        "question": "Is there a campus tour available for prospective students?",
        "answer": "[Sample College Info] Guided campus tours for prospective students and parents are hosted every Wednesday and Saturday between 10:00 AM and 3:00 PM upon prior registration.",
    },
    {
        "category": "Courses",
        "question": "What is the syllabus for first-year engineering students?",
        "answer": "[Sample College Info] First-year B.Tech students study Engineering Mathematics, Physics, Chemistry, Programming in C/Python, Basic Electrical Engineering, and Communication Skills.",
    },
    {
        "category": "Examinations",
        "question": "What should I do if I lose my hall ticket or student ID card?",
        "answer": "[Sample College Info] Report the loss to the Examination Cell or Student Welfare Office immediately to obtain a duplicate hall ticket or replacement smart ID card.",
    },
    {
        "category": "Placements",
        "question": "What is the average and highest placement package?",
        "answer": "[Sample College Info] In recent sample placement cycles, average packages were around INR 6.2 LPA with top offers exceeding INR 18 LPA in software and product roles.",
    },
    {
        "category": "Hostel",
        "question": "Are laundry and medical aid available for hostel students?",
        "answer": "[Sample College Info] Yes, automated laundry facilities and a 24/7 on-call ambulance linked to the campus infirmary are available to all hostel residents.",
    },
    {
        "category": "Library",
        "question": "Are printing and scanning services available in the library?",
        "answer": "[Sample College Info] A self-service printing, photocopying, and scanning kiosk is located on the ground floor of the Central Library for academic materials.",
    },
]


def ensure_database_exists() -> None:
    """Create the configured MySQL database if it does not already exist."""
    conn = get_connection(include_database=False)
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def apply_schema() -> None:
    """Execute SQL statements from database/schema.sql."""
    schema_path = Path(__file__).resolve().parent / "schema.sql"
    sql_text = schema_path.read_text(encoding="utf-8")
    statements = [stmt.strip() for stmt in sql_text.split(";") if stmt.strip()]

    conn = get_connection(include_database=True)
    cursor = conn.cursor()
    try:
        for statement in statements:
            cursor.execute(statement)
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def seed_faqs() -> tuple[int, int]:
    """Insert sample FAQs idempotently and return (inserted_count, total_count)."""
    conn = get_connection(include_database=True)
    cursor = conn.cursor()
    inserted = 0
    try:
        for faq in SAMPLE_FAQS:
            cursor.execute(
                "INSERT IGNORE INTO faqs (question, answer, category) VALUES (%s, %s, %s)",
                (faq["question"], faq["answer"], faq["category"]),
            )
            inserted += cursor.rowcount
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    return inserted, count_faqs()


def ensure_initial_admin() -> str:
    """Create the initial admin account securely without hardcoded passwords."""
    if count_admins() > 0:
        return "Admin account already exists; skipping admin creation."

    username = os.getenv("ADMIN_USERNAME", "admin").strip() or "admin"
    password = os.getenv("ADMIN_PASSWORD", "").strip()

    if not password:
        if sys.stdin.isatty():
            print("\n--- Secure First-Time Admin Account Setup ---")
            while True:
                password = getpass.getpass(
                    f"Enter password for initial admin '{username}' (min 8 chars): "
                )
                if len(password) < 8:
                    print("Password must be at least 8 characters long.")
                    continue
                confirm = getpass.getpass("Confirm admin password: ")
                if password != confirm:
                    print("Passwords do not match. Please try again.")
                    continue
                break
        else:
            return (
                "No admin account exists and ADMIN_PASSWORD is not set in .env. "
                "Set ADMIN_PASSWORD in .env or run interactively to create the admin account."
            )

    if len(password) < 8:
        raise ValueError("ADMIN_PASSWORD must be at least 8 characters long.")

    bcrypt = Bcrypt()
    password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
    create_admin(username=username, password_hash=password_hash)
    return f"Created initial admin account '{username}' securely."


def initialize_database() -> None:
    """Run full database initialization and print verification summary."""
    print(f"Connecting to MySQL at {Config.DB_HOST}:{Config.DB_PORT}...")
    ensure_database_exists()
    print(f"Database '{Config.DB_NAME}' is ready.")

    apply_schema()
    print("Database tables verified/created from database/schema.sql.")

    inserted, total = seed_faqs()
    print(f"Sample FAQs processed: {inserted} newly inserted, {total} total FAQs in database.")

    admin_status = ensure_initial_admin()
    print(admin_status)


if __name__ == "__main__":
    try:
        initialize_database()
    except MySQLError as exc:
        print(f"MySQL initialization failed: {exc}")
        print(
            "Verify that MySQL Server is running and your .env credentials "
            "(DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME) are correct."
        )
        raise SystemExit(1) from exc
    except Exception as exc:
        print(f"Initialization error: {exc}")
        raise SystemExit(1) from exc
