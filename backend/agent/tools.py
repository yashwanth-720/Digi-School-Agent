import json
import ast
from datetime import datetime, date, timedelta
from typing import List, Optional
from services import school_service

def get_contents() -> dict:
    """Get all school contents"""
    return school_service.get_all_contents()

def get_homework_by_date(target_date: str) -> dict:
    """Get homework for a specific date (supports: 'today', 'yesterday', 'tomorrow', '2026-11-05', 'Nov 5th', etc.)"""
    try:
        query_lower = target_date.lower().strip()
        today = date.today()
        
        if query_lower in ["today", "now"]:
            parsed_date = today
        elif query_lower == "yesterday":
            parsed_date = today - timedelta(days=1)
        elif query_lower == "tomorrow":
            parsed_date = today + timedelta(days=1)
        elif 'nov' in query_lower:
            import re
            day_match = re.search(r'(\d+)', query_lower)
            if day_match:
                day = int(day_match.group(1))
                parsed_date = date(today.year, 11, day)
            else:
                parsed_date = today
        else:
            # Attempt direct ISO parse or fallback to regex extraction
            import re
            iso_match = re.search(r'\d{4}-\d{2}-\d{2}', query_lower)
            if iso_match:
                parsed_date = datetime.strptime(iso_match.group(0), "%Y-%m-%d").date()
            else:
                # Try standard parsing
                try:
                    parsed_date = datetime.strptime(query_lower, "%Y-%m-%d").date()
                except ValueError:
                    parsed_date = today
        
        return school_service.get_homework_by_date(parsed_date)
    except Exception as e:
        return {"error": f"Invalid date format: {str(e)}"}


def get_announcements_by_period(period: str) -> dict:
    """Get announcements for a specific period (e.g., 'this week', 'today', 'last week')"""
    return school_service.get_announcements_by_period(period)

def update_content_title(content_id: int, new_title: str) -> dict:
    """Update the title of a specific content item"""
    return school_service.update_content_title(content_id, new_title)

def update_homework_title(subject: str, date_filter: str, new_title: str) -> dict:
    """Update homework title for a specific subject and date (e.g., 'today's Maths homework')"""
    try:
        # Parse date filter
        if 'today' in date_filter.lower():
            target_date = date.today()
        else:
            target_date = datetime.strptime(date_filter, "%Y-%m-%d").date()
        
        return school_service.update_homework_title(subject, target_date, new_title)
    except Exception as e:
        return {"error": f"Could not update homework: {str(e)}"}

def delete_announcement(announcement_description: str) -> dict:
    """Delete an announcement based on its description or keywords"""
    return school_service.delete_announcement_by_description(announcement_description)

def upload_notes(class_name: str, subject: str, title: str, description: str = "", teacher_id: str = "system") -> dict:
    """Upload new notes for a specific class and subject"""
    return school_service.create_notes(class_name, subject, title, description, teacher_id)

def search_content_by_keywords(keywords: str, content_type: str = "") -> dict:
    """Search content by keywords and optionally filter by content type"""
    return school_service.search_content(keywords, content_type)

def get_content_by_class_and_subject(class_name: str, subject: str = "") -> dict:
    """Get content filtered by class and optionally by subject"""
    return school_service.get_content_by_class_and_subject(class_name, subject)

def get_total_content_count() -> dict:
    """Get the total number of contents uploaded"""
    return school_service.get_total_content_count()

def get_homework_count_by_class(class_name: str) -> dict:
    """Get the number of homework entries for a specific class"""
    return school_service.get_homework_count_by_class(class_name)

def get_subject_with_most_materials() -> dict:
    """Get the subject with the most uploaded materials"""
    return school_service.get_subject_with_most_materials()

def get_content_analytics() -> dict:
    """Get comprehensive analytics about all content"""
    return school_service.get_content_analytics()

def get_content_count_by_type() -> dict:
    """Get count of content by type (homework, notes, announcements)"""
    return school_service.get_content_count_by_type()

def get_content_count_by_class() -> dict:
    """Get count of content by class"""
    return school_service.get_content_count_by_class()

def get_most_recent_teacher_upload() -> dict:
    """Get the teacher who uploaded content most recently"""
    return school_service.get_most_recent_teacher_upload()

def get_teachers_who_uploaded_homework_this_week() -> dict:
    """Get list of all teachers who uploaded homework this week"""
    return school_service.get_teachers_who_uploaded_homework_this_week()

def get_class_with_most_uploads() -> dict:
    """Get the class that has received the most uploads"""
    return school_service.get_class_with_most_uploads()

def get_teacher_activity_report() -> dict:
    """Get comprehensive teacher activity report"""
    return school_service.get_teacher_activity_report()

def get_upload_timeline() -> dict:
    """Get timeline of recent uploads with teacher and content details"""
    return school_service.get_upload_timeline()

def get_teacher_content_by_type(teacher_id: str = "") -> dict:
    """Get content breakdown by type for a specific teacher or all teachers"""
    return school_service.get_teacher_content_by_type(teacher_id)
# ----------------- Multi-modal Teacher Profile Tools -----------------

def create_teacher_profile(teacher_id: str, name: str, subject_specialization: str, department: str) -> dict:
    """Create a new teacher profile with multi-modal data"""
    from models.data_model import TeacherProfile
    teacher = TeacherProfile(
        teacher_id=teacher_id,
        name=name,
        subject_specialization=subject_specialization,
        department=department
    )
    return school_service.create_teacher_profile(teacher)

def get_all_teacher_profiles() -> dict:
    """Get all teacher profiles"""
    return school_service.get_all_teacher_profiles()

def get_department_with_most_notes() -> dict:
    """Get which department uploaded the most notes overall"""
    return school_service.get_department_with_most_notes()

def get_science_department_uploads() -> dict:
    """Get how many uploads were made by teachers in the Science department"""
    return school_service.get_science_department_uploads()

def get_school_overview() -> dict:
    """Get a comprehensive overview of the school's current status and key metrics"""
    return school_service.get_school_overview()

def get_content_trends() -> dict:
    """Get trends and patterns in content uploads over time"""
    return school_service.get_content_trends()

def get_subject_comparison() -> dict:
    """Compare content distribution across different subjects"""
    return school_service.get_subject_comparison()

def get_class_performance_summary() -> dict:
    """Get summary of content activity across different classes"""
    return school_service.get_class_performance_summary()
def create_announcement(title: str, description: str, class_name: str = "", teacher_id: str = "system") -> dict:
    """Create a new announcement"""
    return school_service.create_announcement(title, description, class_name, teacher_id)

def update_announcement_title(announcement_keywords: str, new_title: str) -> dict:
    """Update announcement title based on keywords"""
    return school_service.update_announcement_title(announcement_keywords, new_title)

def update_announcement_description(announcement_keywords: str, new_description: str) -> dict:
    """Update announcement description based on keywords"""
    return school_service.update_announcement_description(announcement_keywords, new_description)

def edit_announcement_details(announcement_keywords: str, new_title: str = "", new_description: str = "", new_class: str = "") -> dict:
    """Edit multiple announcement details at once"""
    return school_service.edit_announcement_details(announcement_keywords, new_title, new_description, new_class)

def get_announcement_details(announcement_keywords: str) -> dict:
    """Get detailed information about specific announcements"""
    return school_service.get_announcement_details(announcement_keywords)
def update_notes_by_subject(subject: str, class_name: str = "", new_title: str = "", new_description: str = "") -> dict:
    """Update notes based on subject and optionally class name"""
    return school_service.update_notes_by_subject(subject, class_name, new_title, new_description)

def update_notes_by_keywords(keywords: str, new_title: str = "", new_description: str = "") -> dict:
    """Update notes based on keywords in title or description"""
    return school_service.update_notes_by_keywords(keywords, new_title, new_description)

def update_content_by_keywords(keywords: str, content_type: str = "", new_title: str = "", new_description: str = "") -> dict:
    """Update any content (homework, notes, announcements) based on keywords"""
    return school_service.update_content_by_keywords(keywords, content_type, new_title, new_description)