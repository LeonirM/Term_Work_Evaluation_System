"""
Weak Subject Detector
Finds the subject with the lowest weighted score and suggests a focus area.
"""

def detect_weak_subject(subject_score_map):
    """
    subject_score_map: dict {subject_name: score}
    Returns: (weak_subject_name, score) or (None, None)
    """
    if not subject_score_map:
        return None, None
    
    weak = min(subject_score_map, key=subject_score_map.get)
    score = round(subject_score_map[weak], 2)
    
    if score < 40:
        return weak, score
        
    return None, None


def get_focus_suggestion(weak_subject, score):
    if weak_subject is None:
        return "Keep up the good work across all subjects!"
    if score < 40:
        return f"Critical: You need immediate attention in {weak_subject}. Consider extra tutoring and practice tests."
    elif score < 60:
        return f"Focus area: Improve your performance in {weak_subject} through regular revision and assignments."
    else:
        return f"Minor improvement needed in {weak_subject}. Consistent study habits will help."
