"""
Improvement Recommendation Model
Generates personalized advice messages based on:
- Attendance percentage
- Internal marks percentage
- Assignment marks percentage
- Overall final score
"""

def generate_recommendations(avg_attendance_pct, avg_internal_pct, avg_assignment_pct, final_score, weak_subject=None):
    """
    Returns a list of advice strings and a summary message.
    """
    advice = []

    # Attendance
    if avg_attendance_pct < 60:
        advice.append("⚠️ Your attendance is critically low (below 60%). Regular attendance is mandatory for eligibility. Attend all classes immediately.")
    elif avg_attendance_pct < 75:
        advice.append("📅 Your attendance is below the required 75%. Try to attend more classes to avoid academic penalties.")
    else:
        advice.append("✅ Good attendance! Keep maintaining regular class presence.")

    # Internal marks
    if avg_internal_pct < 40:
        advice.append("📝 Internal marks are very low. Focus on class tests, participate actively in class, and seek help from teachers.")
    elif avg_internal_pct < 60:
        advice.append("📚 Internal marks need improvement. Review your class notes regularly and attempt all internal assessments.")
    else:
        advice.append("✅ Good internal performance! Keep up with your consistent class engagement.")

    # Assignment marks
    if avg_assignment_pct < 40:
        advice.append("📋 Assignment submission is poor. Submit all pending assignments and ensure quality work in future assignments.")
    elif avg_assignment_pct < 60:
        advice.append("✏️ Assignment scores can be improved. Submit assignments on time and refer additional resources.")
    else:
        advice.append("✅ Great assignment completion rate! Keep submitting quality work.")

    # Weak subject
    if weak_subject:
        advice.append(f"🎯 Focus specifically on {weak_subject} – this is your weakest subject. Dedicate extra study time to it.")

    # Overall summary
    if final_score >= 80:
        summary = "🌟 Excellent performance! You are among the top performers. Keep it up!"
    elif final_score >= 65:
        summary = "👍 Good performance overall. A little more effort can push you to excellence."
    elif final_score >= 50:
        summary = "📈 Average performance. Focus on weak areas to improve your grade."
    elif final_score >= 40:
        summary = "⚠️ Below average performance. Seek teacher guidance and increase your study hours."
    else:
        summary = "🚨 Critical risk! Immediate intervention needed. Contact your teacher or academic counselor."

    return advice, summary
