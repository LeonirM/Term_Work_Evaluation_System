"""
Grade Calculation Engine
New Marks Components: CA1, Midsem, CA2, Endsem, Practical, Mini Project
"""

def calculate_subject_result(ca1, midsem, ca2, endsem, practical, miniproject, max_endsem, total_max=100):
    """Calculates total marks, percentage, grade, grade points, and pass/fail status."""
    total_obtained = ca1 + midsem + ca2 + endsem + practical + miniproject
    percentage = (total_obtained / total_max * 100) if total_max > 0 else 0
    percentage = round(percentage, 2)
    
    # Passing Criteria: Total >= 40 AND Endsem >= 20 (Wait, user said Endsem >= 20/60. We'll use 20 as threshold, but it might be proportional. Let's use absolute 20 as requested)
    if total_obtained < 40 or endsem < 20:
        return {
            'total_marks': round(total_obtained, 2),
            'percentage': percentage,
            'grade': 'FF',
            'grade_points': 0,
            'result_status': 'FAIL'
        }
        
    grade = assign_grade(percentage)
    grade_points = get_grade_points(grade)
    
    return {
        'total_marks': round(total_obtained, 2),
        'percentage': percentage,
        'grade': grade,
        'grade_points': grade_points,
        'result_status': 'PASS'
    }

def assign_grade(percentage):
    """Assign grade letter based on percentage."""
    if percentage >= 91: return 'EX'
    elif percentage >= 86: return 'AA'
    elif percentage >= 81: return 'AB'
    elif percentage >= 76: return 'BB'
    elif percentage >= 71: return 'BC'
    elif percentage >= 66: return 'CC'
    elif percentage >= 61: return 'CD'
    elif percentage >= 56: return 'DD'
    elif percentage >= 51: return 'DE'
    elif percentage >= 40: return 'EE'
    else: return 'FF'

def get_grade_points(grade):
    """Returns the 10-point scale value for a grade."""
    points = {
        'EX': 10, 'AA': 9, 'AB': 8.5, 'BB': 8, 
        'BC': 7.5, 'CC': 7, 'CD': 6.5, 'DD': 6, 
        'DE': 5.5, 'EE': 5, 'FF': 0
    }
    return points.get(grade, 0)

def calculate_sgpa(subject_results):
    """
    Calculates SGPA: sum(credits * grade_points) / sum(credits)
    subject_results: list of dicts with 'credits' and 'grade_points'
    """
    total_credit_points = 0
    total_credits = 0
    
    for r in subject_results:
        credits = r.get('credits', 3)
        points = r.get('grade_points', 0)
        
        total_credit_points += (points * credits)
        total_credits += credits
        
    if total_credits == 0:
        return 0.0
    return round(total_credit_points / total_credits, 2)

def calculate_cgpa(semester_results):
    """
    Calculates CGPA across multiple semesters.
    semester_results: list of dicts with 'total_credits' and 'total_credit_points'
    """
    total_credit_points = 0
    total_credits = 0
    
    for r in semester_results:
        total_credit_points += r.get('total_credit_points', 0)
        total_credits += r.get('total_credits', 0)
        
    if total_credits == 0:
        return 0.0
    return round(total_credit_points / total_credits, 2)
