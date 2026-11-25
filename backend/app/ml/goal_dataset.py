from typing import List, Tuple

DATASET_PROVENANCE = (
    "Curated synthetic benchmark dataset authored for AgentOS demo-mode goal routing "
    "(not derived from external production user logs; metrics on small datasets should be "
    "interpreted with stratification and held-out evaluation)."
)

# Each tuple is (goal_text, label)
GOAL_TRAINING_DATA: List[Tuple[str, str]] = [
    # exam_study
    ("Prepare for data structures and algorithms midterm exam next week", "exam_study"),
    ("Revise operating systems chapters 1 to 5 before university test", "exam_study"),
    ("Solve past 5 years gate computer science question papers", "exam_study"),
    ("Finish flashcards and practice quiz for biology finals", "exam_study"),
    ("Study linear algebra eigenvalues and practice mock problems", "exam_study"),
    ("Summarize lecture notes on database normalization for exam", "exam_study"),
    ("Complete timed practice test for cloud certification exam", "exam_study"),
    ("Memorize key formulas and derivations for physics quiz", "exam_study"),
    ("Review distributed systems consensus notes before viva", "exam_study"),
    ("Practice 30 numerical problems on thermodynamics before test", "exam_study"),
    ("Create cheat sheet for statistics and probability final exam", "exam_study"),
    ("Work through sample papers for accounting certification test", "exam_study"),

    # fitness_health
    ("Run 5 km three times a week to build stamina", "fitness_health"),
    ("Do 45 minute strength training workout four days a week", "fitness_health"),
    ("Sleep 7.5 hours every night and track recovery", "fitness_health"),
    ("Hit 8000 steps daily and stretch after desk work", "fitness_health"),
    ("Follow high protein meal prep and drink 3 liters of water", "fitness_health"),
    ("Complete mobility and yoga routine every morning for a month", "fitness_health"),
    ("Cycle 20 km on Saturday morning without skipping warmups", "fitness_health"),
    ("Cut added sugar on weekdays and log workouts consistently", "fitness_health"),
    ("Build upper body push pull routine and track lifting weights", "fitness_health"),
    ("Go for a brisk 30 minute walk after dinner daily", "fitness_health"),
    ("Improve core stability and posture with daily exercises", "fitness_health"),
    ("Train for a 10k fun run over the next six weeks", "fitness_health"),

    # career_job
    ("Update resume with quantified project impact and tailor for backend roles", "career_job"),
    ("Practice system design interview questions twice a week", "career_job"),
    ("Apply to 15 relevant software engineering openings and track follow ups", "career_job"),
    ("Prepare behavioral stories using STAR method for upcoming interviews", "career_job"),
    ("Revise SQL joins, indexing, and coding interview patterns", "career_job"),
    ("Reach out to alumni and engineers for informational chats", "career_job"),
    ("Build portfolio case study walkthrough for ML engineer interviews", "career_job"),
    ("Do two mock technical interviews before next month", "career_job"),
    ("Refine LinkedIn summary and GitHub pinned repositories", "career_job"),
    ("Prepare salary negotiation talking points and role questions", "career_job"),
    ("Practice data cleaning and pandas challenges for analyst interviews", "career_job"),
    ("Review company engineering blog posts before final round", "career_job"),

    # coding_project
    ("Implement FastAPI endpoints and add unit tests with pytest", "coding_project"),
    ("Refactor vector search pipeline and benchmark retrieval latency", "coding_project"),
    ("Set up GitHub Actions CI workflow to run lint and tests", "coding_project"),
    ("Fix bug in React state management and improve form validation", "coding_project"),
    ("Containerize backend service with Docker and verify healthchecks", "coding_project"),
    ("Add SQLite indexing and migration checks for task tables", "coding_project"),
    ("Build evaluation script comparing prompt templates on sample queries", "coding_project"),
    ("Clean up modular service boundaries and add structured logging", "coding_project"),
    ("Write integration test for webhook retry and error handling", "coding_project"),
    ("Optimize frontend bundle size and fix responsive layout issues", "coding_project"),
    ("Add experiment tracking wrapper around model training runs", "coding_project"),
    ("Debug async worker timeout and add graceful fallback", "coding_project"),

    # personal_errands
    ("Book dentist appointment and pick up prescription medicines", "personal_errands"),
    ("Renew vehicle insurance and pay monthly utility bills on time", "personal_errands"),
    ("Declutter study desk, organize cables, and buy groceries", "personal_errands"),
    ("Call bank to resolve card limit and download tax statement", "personal_errands"),
    ("Get passport documents printed and schedule travel booking", "personal_errands"),
    ("Clean room, do laundry, and restock household supplies", "personal_errands"),
    ("Return online order package and visit post office", "personal_errands"),
    ("Schedule home internet technician visit for weekend slot", "personal_errands"),
    ("Backup laptop files to external drive and clear downloads folder", "personal_errands"),
    ("Buy birthday gift and confirm family dinner plans", "personal_errands"),
    ("Update address on bank account and check subscription renewals", "personal_errands"),
    ("Pick up dry cleaning and refill water filter cartridges", "personal_errands"),
]

# Held-out evaluation set (disjoint from GOAL_TRAINING_DATA)
GOAL_HOLDOUT_TEST_DATA: List[Tuple[str, str]] = [
    ("Study organic chemistry reaction mechanisms for upcoming test", "exam_study"),
    ("Revise computer networks TCP congestion control before finals", "exam_study"),
    ("Practice 20 calculus integration problems for math quiz", "exam_study"),
    ("Do 30 minute HIIT cardio session and stretch hamstrings", "fitness_health"),
    ("Maintain 8 hours of sleep and track daily water intake", "fitness_health"),
    ("Jog 3 km in the morning and log weekly fitness consistency", "fitness_health"),
    ("Prepare system design notes on rate limiters for job interviews", "career_job"),
    ("Tailor resume bullets and apply to python backend positions", "career_job"),
    ("Practice SQL window functions and behavioral answers for hiring loop", "career_job"),
    ("Add pytest coverage for API error responses and CI pipeline", "coding_project"),
    ("Profile database queries and optimize slow endpoint in FastAPI", "coding_project"),
    ("Write clean CLI script to export experiment metrics to JSON", "coding_project"),
    ("Pay electricity bill, buy groceries, and schedule doctor checkup", "personal_errands"),
    ("Renew gym membership, pick up parcel, and organize bills", "personal_errands"),
    ("Back up important folders and book train tickets for trip", "personal_errands"),
]