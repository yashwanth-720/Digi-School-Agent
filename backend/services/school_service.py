from typing import List, Optional
from datetime import datetime, date, timedelta
from threading import RLock
from models.data_model import SchoolContent, TeacherProfile
from repos.school_repo import SchoolContentRepo, TeacherRepo
from fastapi.encoders import jsonable_encoder
from services.enhanced_service import (
    create_bulk_content,
    get_all_contents_paginated,
    advanced_search,
    update_content_enhanced,
    increment_views,
    send_content_notification,
    get_analytics_dashboard,
    export_contents,
    get_scheduled_content,
    get_content_by_tags,
    get_engagement_metrics
)
from core.cache import CacheManager


# Fast in-memory query cache for sub-millisecond tool reads
_QUERY_CACHE = {
    "contents": None,
    "last_updated": 0
}
_QUERY_CACHE_LOCK = RLock()

def invalidate_cache():
    with _QUERY_CACHE_LOCK:
        _QUERY_CACHE["contents"] = None
    CacheManager.invalidate_pattern("analytics")

def create_content(content: SchoolContent) -> SchoolContent:
    invalidate_cache()
    return SchoolContentRepo.create(content)

def get_all_contents() -> List[SchoolContent]:
    import time
    now = time.time()
    with _QUERY_CACHE_LOCK:
        if _QUERY_CACHE["contents"] is not None and (now - _QUERY_CACHE["last_updated"]) < 5.0:
            return _QUERY_CACHE["contents"]

        contents = SchoolContentRepo.get_all()
        response = jsonable_encoder(contents)
        _QUERY_CACHE["contents"] = response
        _QUERY_CACHE["last_updated"] = now
        return response

def get_content_by_id(content_id: int) -> Optional[SchoolContent]:
    return SchoolContentRepo.get_by_id(content_id)

def update_content(content_id: int, update_data: dict) -> Optional[SchoolContent]:
    invalidate_cache()
    return SchoolContentRepo.update(content_id, update_data)

def delete_content(content_id: int) -> bool:
    invalidate_cache()
    return SchoolContentRepo.delete(content_id)


def get_homework_by_date(target_date: date) -> dict:
    """Get homework for a specific date"""
    try:
        contents = SchoolContentRepo.get_all()
        homework_list = []
        
        for content in contents:
            if (content.content_type.lower() == 'homework' and 
                content.date_uploaded == target_date):
                homework_list.append(jsonable_encoder(content))
        
        return {
            "date": str(target_date),
            "homework_count": len(homework_list),
            "homework": homework_list
        }
    except Exception as e:
        return {"error": str(e)}

def get_announcements_by_period(period: str) -> dict:
    """Get announcements for a specific period"""
    try:
        contents = SchoolContentRepo.get_all()
        announcements = []
        
        # Calculate date range based on period
        today = date.today()
        if period.lower() == 'today':
            start_date = end_date = today
        elif 'this week' in period.lower():
            start_date = today - timedelta(days=today.weekday())
            end_date = start_date + timedelta(days=6)
        elif 'last week' in period.lower():
            start_date = today - timedelta(days=today.weekday() + 7)
            end_date = start_date + timedelta(days=6)
        else:
            # Default to this week
            start_date = today - timedelta(days=today.weekday())
            end_date = start_date + timedelta(days=6)
        
        for content in contents:
            if (content.content_type.lower() == 'announcement' and 
                start_date <= content.date_uploaded <= end_date):
                announcements.append(jsonable_encoder(content))
        
        return {
            "period": period,
            "date_range": f"{start_date} to {end_date}",
            "announcement_count": len(announcements),
            "announcements": announcements
        }
    except Exception as e:
        return {"error": str(e)}

def update_content_title(content_id: int, new_title: str) -> dict:
    """Update the title of a specific content item"""
    try:
        updated_content = SchoolContentRepo.update(content_id, {"title": new_title})
        if updated_content:
            return {
                "success": True,
                "message": f"Title updated successfully",
                "content": jsonable_encoder(updated_content)
            }
        else:
            return {"error": "Content not found"}
    except Exception as e:
        return {"error": str(e)}

def update_homework_title(subject: str, target_date: date, new_title: str) -> dict:
    """Update homework title for a specific subject and date"""
    try:
        contents = SchoolContentRepo.get_all()
        updated_count = 0
        
        for content in contents:
            if (content.content_type.lower() == 'homework' and 
                content.subject and content.subject.lower() == subject.lower() and
                content.date_uploaded == target_date):
                SchoolContentRepo.update(content.content_id, {"title": new_title})
                updated_count += 1
        
        if updated_count > 0:
            return {
                "success": True,
                "message": f"Updated {updated_count} homework title(s) for {subject} on {target_date}",
                "updated_count": updated_count
            }
        else:
            # Find available homework for the subject
            subject_homework = [c for c in contents if c.content_type.lower() == 'homework' and 
                              c.subject and c.subject.lower() == subject.lower()]
            
            if subject_homework:
                homework_list = [f"'{c.title}' (uploaded on {c.date_uploaded})" for c in subject_homework[:3]]
                return {
                    "error": f"No {subject} homework found for {target_date}",
                    "available_homework": homework_list,
                    "suggestion": f"Available {subject} homework found on other dates. Try specifying a different date or use 'update content title' with the specific homework ID."
                }
            else:
                # Show all available homework subjects
                all_homework = [c for c in contents if c.content_type.lower() == 'homework']
                subjects = list(set([c.subject for c in all_homework if c.subject]))
                return {
                    "error": f"No {subject} homework found",
                    "available_subjects": subjects,
                    "suggestion": f"Try one of these subjects: {', '.join(subjects[:5])}"
                }
    except Exception as e:
        return {"error": str(e)}

def delete_announcement_by_description(description_keywords: str) -> dict:
    """Delete announcements based on description or title keywords"""
    try:
        contents = SchoolContentRepo.get_all()
        deleted_count = 0
        matching_announcements = []
        
        # First, find all matching announcements
        for content in contents:
            if content.content_type.lower() == 'announcement':
                # Check both title and description for matches
                title_text = content.title.lower() if content.title else ""
                desc_text = content.description.lower() if content.description else ""
                search_text = f"{title_text} {desc_text}"
                
                # Check for exact phrase match or individual keywords
                keywords_lower = description_keywords.lower()
                if (keywords_lower in search_text or 
                    any(keyword.strip() in search_text for keyword in keywords_lower.split())):
                    matching_announcements.append(content)
        
        # Delete matching announcements
        for content in matching_announcements:
            if SchoolContentRepo.delete(content.content_id):
                deleted_count += 1
        
        if deleted_count > 0:
            return {
                "success": True,
                "message": f"Deleted {deleted_count} announcement(s) matching '{description_keywords}'",
                "deleted_count": deleted_count
            }
        else:
            # List all announcements to help user understand what's available
            all_announcements = [c for c in contents if c.content_type.lower() == 'announcement']
            announcement_list = [f"'{c.title}' - {c.description[:50]}..." if c.description else f"'{c.title}'" 
                               for c in all_announcements[:5]]  # Show first 5
            
            return {
                "error": f"No announcements found matching '{description_keywords}'",
                "available_announcements": announcement_list,
                "total_announcements": len(all_announcements),
                "suggestion": "Try using keywords from the title or description of the announcement you want to delete."
            }
    except Exception as e:
        return {"error": str(e)}

def create_notes(class_name: str, subject: str, title: str, description: str = "", teacher_id: str = "system") -> dict:
    """Create new notes for a specific class and subject"""
    try:
        new_content = SchoolContent(
            teacher_id=teacher_id,
            class_name=class_name,
            subject=subject,
            content_type="notes",
            title=title,
            description=description if description.strip() else f"Notes for {class_name} {subject}"
        )
        
        created_content = SchoolContentRepo.create(new_content)
        return {
            "success": True,
            "message": f"Notes uploaded successfully for {class_name} {subject}",
            "content": jsonable_encoder(created_content)
        }
    except Exception as e:
        return {"error": str(e)}

def search_content(keywords: str, content_type: str = "") -> dict:
    """Search content by keywords and optionally filter by content type"""
    try:
        contents = SchoolContentRepo.get_all()
        matching_content = []
        
        for content in contents:
            # Check if content type matches (if specified)
            if content_type and content_type.strip() and content.content_type.lower() != content_type.lower():
                continue
            
            # Search in title and description
            search_text = f"{content.title} {content.description or ''}".lower()
            if any(keyword.lower() in search_text for keyword in keywords.split()):
                matching_content.append(jsonable_encoder(content))
        
        return {
            "keywords": keywords,
            "content_type_filter": content_type,
            "result_count": len(matching_content),
            "results": matching_content
        }
    except Exception as e:
        return {"error": str(e)}

def get_content_by_class_and_subject(class_name: str, subject: str = "") -> dict:
    """Get content filtered by class and optionally by subject"""
    try:
        contents = SchoolContentRepo.get_all()
        filtered_content = []
        
        for content in contents:
            if content.class_name.lower() == class_name.lower():
                if not subject or not subject.strip() or (content.subject and content.subject.lower() == subject.lower()):
                    filtered_content.append(jsonable_encoder(content))
        
        return {
            "class_name": class_name,
            "subject": subject,
            "result_count": len(filtered_content),
            "content": filtered_content
        }
    except Exception as e:
        return {"error": str(e)}

def get_total_content_count() -> dict:
    """Get the total number of contents uploaded"""
    try:
        contents = SchoolContentRepo.get_all()
        total_count = len(contents)
        
        return {
            "total_content_count": total_count,
            "message": f"Total of {total_count} contents have been uploaded to the system"
        }
    except Exception as e:
        return {"error": str(e)}

def get_homework_count_by_class(class_name: str) -> dict:
    """Get the number of homework entries for a specific class"""
    try:
        contents = SchoolContentRepo.get_all()
        homework_count = 0
        
        for content in contents:
            if (content.content_type.lower() == 'homework' and 
                content.class_name.lower() == class_name.lower()):
                homework_count += 1
        
        return {
            "class_name": class_name,
            "homework_count": homework_count,
            "message": f"There are {homework_count} homework entries for {class_name}"
        }
    except Exception as e:
        return {"error": str(e)}

def get_subject_with_most_materials() -> dict:
    """Get the subject with the most uploaded materials"""
    try:
        contents = SchoolContentRepo.get_all()
        subject_counts = {}
        
        for content in contents:
            if content.subject:
                subject = content.subject
                subject_counts[subject] = subject_counts.get(subject, 0) + 1
        
        if not subject_counts:
            return {"message": "No subjects found with uploaded materials"}
        
        # Find subject with maximum count
        max_subject = max(subject_counts, key=subject_counts.get)
        max_count = subject_counts[max_subject]
        
        return {
            "subject_with_most_materials": max_subject,
            "material_count": max_count,
            "message": f"{max_subject} has the most uploaded materials with {max_count} items",
            "all_subject_counts": subject_counts
        }
    except Exception as e:
        return {"error": str(e)}

def get_content_analytics() -> dict:
    """Get comprehensive analytics about all content"""
    try:
        contents = SchoolContentRepo.get_all()
        
        # Initialize counters
        total_count = len(contents)
        type_counts = {}
        class_counts = {}
        subject_counts = {}
        teacher_counts = {}
        
        for content in contents:
            # Count by type
            content_type = content.content_type
            type_counts[content_type] = type_counts.get(content_type, 0) + 1
            
            # Count by class
            class_name = content.class_name
            class_counts[class_name] = class_counts.get(class_name, 0) + 1
            
            # Count by subject
            if content.subject:
                subject = content.subject
                subject_counts[subject] = subject_counts.get(subject, 0) + 1
            
            # Count by teacher
            teacher = content.teacher_id
            teacher_counts[teacher] = teacher_counts.get(teacher, 0) + 1
        
        # Find top items
        top_subject = max(subject_counts, key=subject_counts.get) if subject_counts else "None"
        top_class = max(class_counts, key=class_counts.get) if class_counts else "None"
        top_teacher = max(teacher_counts, key=teacher_counts.get) if teacher_counts else "None"
        
        return {
            "total_content_count": total_count,
            "content_by_type": type_counts,
            "content_by_class": class_counts,
            "content_by_subject": subject_counts,
            "content_by_teacher": teacher_counts,
            "top_subject": top_subject,
            "top_class": top_class,
            "top_teacher": top_teacher,
            "summary": f"Total: {total_count} items. Top subject: {top_subject}, Top class: {top_class}"
        }
    except Exception as e:
        return {"error": str(e)}

def get_content_count_by_type() -> dict:
    """Get count of content by type (homework, notes, announcements)"""
    try:
        contents = SchoolContentRepo.get_all()
        type_counts = {}
        
        for content in contents:
            content_type = content.content_type
            type_counts[content_type] = type_counts.get(content_type, 0) + 1
        
        return {
            "content_count_by_type": type_counts,
            "total_types": len(type_counts),
            "message": f"Content distribution: {', '.join([f'{k}: {v}' for k, v in type_counts.items()])}"
        }
    except Exception as e:
        return {"error": str(e)}

def get_content_count_by_class() -> dict:
    """Get count of content by class"""
    try:
        contents = SchoolContentRepo.get_all()
        class_counts = {}
        
        for content in contents:
            class_name = content.class_name
            class_counts[class_name] = class_counts.get(class_name, 0) + 1
        
        return {
            "content_count_by_class": class_counts,
            "total_classes": len(class_counts),
            "message": f"Content by class: {', '.join([f'{k}: {v}' for k, v in class_counts.items()])}"
        }
    except Exception as e:
        return {"error": str(e)}

def get_most_recent_teacher_upload() -> dict:
    """Get the teacher who uploaded content most recently"""
    try:
        contents = SchoolContentRepo.get_all()
        if not contents:
            return {"message": "No content uploads found"}
        
        # Sort by date_uploaded in descending order to get most recent
        sorted_contents = sorted(contents, key=lambda x: x.date_uploaded, reverse=True)
        most_recent = sorted_contents[0]
        
        return {
            "most_recent_teacher": most_recent.teacher_id,
            "upload_date": str(most_recent.date_uploaded),
            "content_title": most_recent.title,
            "content_type": most_recent.content_type,
            "class_name": most_recent.class_name,
            "subject": most_recent.subject,
            "message": f"Teacher {most_recent.teacher_id} uploaded content most recently on {most_recent.date_uploaded}"
        }
    except Exception as e:
        return {"error": str(e)}

def get_teachers_who_uploaded_homework_this_week() -> dict:
    """Get list of all teachers who uploaded homework this week"""
    try:
        contents = SchoolContentRepo.get_all()
        
        # Calculate this week's date range
        today = date.today()
        start_of_week = today - timedelta(days=today.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        
        teachers_this_week = set()
        homework_details = []
        
        for content in contents:
            if (content.content_type.lower() == 'homework' and 
                start_of_week <= content.date_uploaded <= end_of_week):
                teachers_this_week.add(content.teacher_id)
                homework_details.append({
                    "teacher_id": content.teacher_id,
                    "title": content.title,
                    "class_name": content.class_name,
                    "subject": content.subject,
                    "date_uploaded": str(content.date_uploaded)
                })
        
        return {
            "teachers_who_uploaded_homework": list(teachers_this_week),
            "total_teachers": len(teachers_this_week),
            "week_range": f"{start_of_week} to {end_of_week}",
            "homework_details": homework_details,
            "message": f"{len(teachers_this_week)} teachers uploaded homework this week: {', '.join(teachers_this_week)}"
        }
    except Exception as e:
        return {"error": str(e)}

def get_class_with_most_uploads() -> dict:
    """Get the class that has received the most uploads"""
    try:
        contents = SchoolContentRepo.get_all()
        class_counts = {}
        
        for content in contents:
            class_name = content.class_name
            class_counts[class_name] = class_counts.get(class_name, 0) + 1
        
        if not class_counts:
            return {"message": "No uploads found"}
        
        # Find class with maximum uploads
        max_class = max(class_counts, key=class_counts.get)
        max_count = class_counts[max_class]
        
        return {
            "class_with_most_uploads": max_class,
            "upload_count": max_count,
            "all_class_counts": class_counts,
            "message": f"{max_class} has received the most uploads with {max_count} items"
        }
    except Exception as e:
        return {"error": str(e)}

def get_teacher_activity_report() -> dict:
    """Get comprehensive teacher activity report"""
    try:
        contents = SchoolContentRepo.get_all()
        
        teacher_stats = {}
        for content in contents:
            teacher_id = content.teacher_id
            if teacher_id not in teacher_stats:
                teacher_stats[teacher_id] = {
                    "total_uploads": 0,
                    "content_types": {},
                    "classes_taught": set(),
                    "subjects_taught": set(),
                    "latest_upload": content.date_uploaded,
                    "earliest_upload": content.date_uploaded
                }
            
            stats = teacher_stats[teacher_id]
            stats["total_uploads"] += 1
            
            # Count by content type
            content_type = content.content_type
            stats["content_types"][content_type] = stats["content_types"].get(content_type, 0) + 1
            
            # Track classes and subjects
            stats["classes_taught"].add(content.class_name)
            if content.subject:
                stats["subjects_taught"].add(content.subject)
            
            # Update date ranges
            if content.date_uploaded > stats["latest_upload"]:
                stats["latest_upload"] = content.date_uploaded
            if content.date_uploaded < stats["earliest_upload"]:
                stats["earliest_upload"] = content.date_uploaded
        
        # Convert sets to lists for JSON serialization
        for teacher_id in teacher_stats:
            teacher_stats[teacher_id]["classes_taught"] = list(teacher_stats[teacher_id]["classes_taught"])
            teacher_stats[teacher_id]["subjects_taught"] = list(teacher_stats[teacher_id]["subjects_taught"])
            teacher_stats[teacher_id]["latest_upload"] = str(teacher_stats[teacher_id]["latest_upload"])
            teacher_stats[teacher_id]["earliest_upload"] = str(teacher_stats[teacher_id]["earliest_upload"])
        
        # Find most active teacher
        most_active_teacher = max(teacher_stats, key=lambda x: teacher_stats[x]["total_uploads"]) if teacher_stats else None
        
        return {
            "teacher_activity_report": teacher_stats,
            "total_teachers": len(teacher_stats),
            "most_active_teacher": most_active_teacher,
            "summary": f"Activity report for {len(teacher_stats)} teachers. Most active: {most_active_teacher}"
        }
    except Exception as e:
        return {"error": str(e)}

def get_upload_timeline() -> dict:
    """Get timeline of recent uploads with teacher and content details"""
    try:
        contents = SchoolContentRepo.get_all()
        
        # Sort by date_uploaded in descending order (most recent first)
        sorted_contents = sorted(contents, key=lambda x: x.date_uploaded, reverse=True)
        
        # Get last 10 uploads for timeline
        recent_uploads = sorted_contents[:10]
        
        timeline = []
        for content in recent_uploads:
            timeline.append({
                "teacher_id": content.teacher_id,
                "date_uploaded": str(content.date_uploaded),
                "title": content.title,
                "content_type": content.content_type,
                "class_name": content.class_name,
                "subject": content.subject,
                "content_id": content.content_id
            })
        
        return {
            "upload_timeline": timeline,
            "total_recent_uploads": len(timeline),
            "message": f"Timeline of {len(timeline)} most recent uploads"
        }
    except Exception as e:
        return {"error": str(e)}

def get_teacher_content_by_type(teacher_id: str = "") -> dict:
    """Get content breakdown by type for a specific teacher or all teachers"""
    try:
        contents = SchoolContentRepo.get_all()
        
        if teacher_id and teacher_id.strip():
            # Filter for specific teacher
            teacher_contents = [c for c in contents if c.teacher_id.lower() == teacher_id.lower()]
            if not teacher_contents:
                return {"error": f"No content found for teacher {teacher_id}"}
            
            type_counts = {}
            for content in teacher_contents:
                content_type = content.content_type
                type_counts[content_type] = type_counts.get(content_type, 0) + 1
            
            return {
                "teacher_id": teacher_id,
                "content_by_type": type_counts,
                "total_content": len(teacher_contents),
                "message": f"Teacher {teacher_id} has uploaded: {', '.join([f'{k}: {v}' for k, v in type_counts.items()])}"
            }
        else:
            # Get breakdown for all teachers
            teacher_type_breakdown = {}
            
            for content in contents:
                teacher = content.teacher_id
                content_type = content.content_type
                
                if teacher not in teacher_type_breakdown:
                    teacher_type_breakdown[teacher] = {}
                
                teacher_type_breakdown[teacher][content_type] = teacher_type_breakdown[teacher].get(content_type, 0) + 1
            
            return {
                "all_teachers_content_breakdown": teacher_type_breakdown,
                "total_teachers": len(teacher_type_breakdown),
                "message": f"Content type breakdown for {len(teacher_type_breakdown)} teachers"
            }
    except Exception as e:
        return {"error": str(e)}

# ----------------- Teacher Profile Services -----------------

def create_teacher_profile(teacher: TeacherProfile) -> dict:
    """Create a new teacher profile"""
    try:
        created_teacher = TeacherRepo.create(teacher)
        return {
            "success": True,
            "message": f"Teacher profile created for {teacher.name}",
            "teacher": jsonable_encoder(created_teacher)
        }
    except Exception as e:
        return {"error": str(e)}

def get_all_teacher_profiles() -> List[TeacherProfile]:
    """Get all teacher profiles"""
    teachers = TeacherRepo.get_all()
    return jsonable_encoder(teachers)

def get_department_with_most_notes() -> dict:
    """Get the department that uploaded the most notes"""
    try:
        contents = SchoolContentRepo.get_all()
        teachers = TeacherRepo.get_all()
        
        # Create teacher_id to department mapping
        teacher_dept_map = {t.teacher_id: t.department for t in teachers}
        
        # Count notes by department
        dept_notes_count = {}
        for content in contents:
            if content.content_type.lower() in ['notes', 'note']:
                dept = teacher_dept_map.get(content.teacher_id, 'Unknown')
                dept_notes_count[dept] = dept_notes_count.get(dept, 0) + 1
        
        if not dept_notes_count:
            return {"message": "No notes found"}
        
        max_dept = max(dept_notes_count, key=dept_notes_count.get)
        max_count = dept_notes_count[max_dept]
        
        return {
            "department_with_most_notes": max_dept,
            "notes_count": max_count,
            "all_department_counts": dept_notes_count,
            "message": f"{max_dept} department uploaded the most notes with {max_count} items"
        }
    except Exception as e:
        return {"error": str(e)}

def get_science_department_uploads() -> dict:
    """Get upload count for Science department teachers"""
    try:
        contents = SchoolContentRepo.get_all()
        teachers = TeacherRepo.get_all()
        
        # Get Science department teachers
        science_teachers = [t.teacher_id for t in teachers if t.department.lower() == 'science']
        
        # Count uploads by Science department teachers
        science_uploads = 0
        upload_details = []
        
        for content in contents:
            if content.teacher_id in science_teachers:
                science_uploads += 1
                upload_details.append({
                    "teacher_id": content.teacher_id,
                    "title": content.title,
                    "content_type": content.content_type,
                    "class_name": content.class_name,
                    "subject": content.subject,
                    "date_uploaded": str(content.date_uploaded)
                })
        
        return {
            "science_department_uploads": science_uploads,
            "science_teachers": science_teachers,
            "upload_details": upload_details,
            "message": f"Science department teachers made {science_uploads} uploads"
        }
    except Exception as e:
        return {"error": str(e)}
def get_school_overview() -> dict:
    """Get a comprehensive overview of the school's current status and key metrics"""
    try:
        contents = SchoolContentRepo.get_all()
        teachers = TeacherRepo.get_all()
        
        total_content = len(contents)
        total_teachers = len(teachers)
        
        # Content type breakdown
        type_counts = {}
        for content in contents:
            type_counts[content.content_type] = type_counts.get(content.content_type, 0) + 1
        
        # Recent activity (last 7 days)
        from datetime import timedelta
        from threading import RLockdelta
        recent_date = date.today() - timedelta(days=7)
        recent_uploads = [c for c in contents if c.date_uploaded >= recent_date]
        
        # Active teachers (uploaded in last 7 days)
        active_teachers = set([c.teacher_id for c in recent_uploads])
        
        return {
            "school_overview": {
                "total_content": total_content,
                "total_teachers": total_teachers,
                "content_breakdown": type_counts,
                "recent_activity": {
                    "uploads_last_7_days": len(recent_uploads),
                    "active_teachers_last_7_days": len(active_teachers)
                }
            },
            "summary": f"School has {total_content} total content items from {total_teachers} teachers. {len(recent_uploads)} uploads in the last week by {len(active_teachers)} active teachers.",
            "insights": [
                f"Most common content type: {max(type_counts, key=type_counts.get) if type_counts else 'None'}",
                f"Recent activity level: {'High' if len(recent_uploads) > 5 else 'Moderate' if len(recent_uploads) > 2 else 'Low'}",
                f"Teacher engagement: {len(active_teachers)}/{total_teachers} teachers active recently"
            ]
        }
    except Exception as e:
        return {"error": str(e)}

def get_content_trends() -> dict:
    """Get trends and patterns in content uploads over time"""
    try:
        contents = SchoolContentRepo.get_all()
        
        # Group by date
        date_counts = {}
        for content in contents:
            upload_date = str(content.date_uploaded)
            date_counts[upload_date] = date_counts.get(upload_date, 0) + 1
        
        # Sort dates
        sorted_dates = sorted(date_counts.items())
        
        # Calculate trends
        total_days = len(sorted_dates)
        avg_per_day = len(contents) / max(total_days, 1)
        
        # Find peak days
        peak_day = max(date_counts, key=date_counts.get) if date_counts else None
        peak_count = date_counts.get(peak_day, 0) if peak_day else 0
        
        return {
            "content_trends": {
                "daily_uploads": dict(sorted_dates),
                "average_per_day": round(avg_per_day, 2),
                "peak_day": peak_day,
                "peak_count": peak_count,
                "total_active_days": total_days
            },
            "summary": f"Content uploads span {total_days} days with an average of {avg_per_day:.1f} uploads per day. Peak activity was on {peak_day} with {peak_count} uploads.",
            "insights": [
                f"Upload consistency: {'Regular' if total_days > 5 else 'Sporadic'}",
                f"Peak activity: {peak_count} uploads on {peak_day}",
                f"Activity level: {'High' if avg_per_day > 2 else 'Moderate' if avg_per_day > 1 else 'Low'}"
            ]
        }
    except Exception as e:
        return {"error": str(e)}

def get_subject_comparison() -> dict:
    """Compare content distribution across different subjects"""
    try:
        contents = SchoolContentRepo.get_all()
        
        subject_stats = {}
        for content in contents:
            if content.subject:
                subject = content.subject
                if subject not in subject_stats:
                    subject_stats[subject] = {
                        "total_content": 0,
                        "content_types": {},
                        "classes": set()
                    }
                
                subject_stats[subject]["total_content"] += 1
                content_type = content.content_type
                subject_stats[subject]["content_types"][content_type] = subject_stats[subject]["content_types"].get(content_type, 0) + 1
                subject_stats[subject]["classes"].add(content.class_name)
        
        # Convert sets to lists for JSON serialization
        for subject in subject_stats:
            subject_stats[subject]["classes"] = list(subject_stats[subject]["classes"])
            subject_stats[subject]["class_count"] = len(subject_stats[subject]["classes"])
        
        # Find top subject
        top_subject = max(subject_stats, key=lambda x: subject_stats[x]["total_content"]) if subject_stats else None
        
        return {
            "subject_comparison": subject_stats,
            "top_subject": top_subject,
            "total_subjects": len(subject_stats),
            "summary": f"Content spans {len(subject_stats)} subjects. {top_subject} leads with {subject_stats[top_subject]['total_content'] if top_subject else 0} items.",
            "insights": [
                f"Most active subject: {top_subject}",
                f"Subject diversity: {len(subject_stats)} different subjects",
                f"Content distribution: {'Balanced' if len(set([s['total_content'] for s in subject_stats.values()])) > len(subject_stats)//2 else 'Concentrated'}"
            ]
        }
    except Exception as e:
        return {"error": str(e)}

def get_class_performance_summary() -> dict:
    """Get summary of content activity across different classes"""
    try:
        contents = SchoolContentRepo.get_all()
        
        class_stats = {}
        for content in contents:
            class_name = content.class_name
            if class_name not in class_stats:
                class_stats[class_name] = {
                    "total_content": 0,
                    "content_types": {},
                    "subjects": set(),
                    "teachers": set()
                }
            
            class_stats[class_name]["total_content"] += 1
            content_type = content.content_type
            class_stats[class_name]["content_types"][content_type] = class_stats[class_name]["content_types"].get(content_type, 0) + 1
            
            if content.subject:
                class_stats[class_name]["subjects"].add(content.subject)
            class_stats[class_name]["teachers"].add(content.teacher_id)
        
        # Convert sets to lists and add counts
        for class_name in class_stats:
            class_stats[class_name]["subjects"] = list(class_stats[class_name]["subjects"])
            class_stats[class_name]["teachers"] = list(class_stats[class_name]["teachers"])
            class_stats[class_name]["subject_count"] = len(class_stats[class_name]["subjects"])
            class_stats[class_name]["teacher_count"] = len(class_stats[class_name]["teachers"])
        
        # Find most active class
        top_class = max(class_stats, key=lambda x: class_stats[x]["total_content"]) if class_stats else None
        
        return {
            "class_performance": class_stats,
            "top_class": top_class,
            "total_classes": len(class_stats),
            "summary": f"Content covers {len(class_stats)} classes. {top_class} is most active with {class_stats[top_class]['total_content'] if top_class else 0} items.",
            "insights": [
                f"Most active class: {top_class}",
                f"Class coverage: {len(class_stats)} different classes",
                f"Average content per class: {len(contents) / len(class_stats):.1f}" if class_stats else "No classes found"
            ]
        }
    except Exception as e:
        return {"error": str(e)}
def create_announcement(title: str, description: str, class_name: str = "", teacher_id: str = "system") -> dict:
    """Create a new announcement"""
    try:
        new_content = SchoolContent(
            teacher_id=teacher_id,
            class_name=class_name if class_name.strip() else "General",
            subject="",
            content_type="announcement",
            title=title,
            description=description
        )
        
        created_content = SchoolContentRepo.create(new_content)
        return {
            "success": True,
            "message": f"Announcement '{title}' created successfully",
            "content": jsonable_encoder(created_content)
        }
    except Exception as e:
        return {"error": str(e)}

def update_announcement_title(announcement_keywords: str, new_title: str) -> dict:
    """Update announcement title based on keywords"""
    try:
        contents = SchoolContentRepo.get_all()
        matching_announcements = []
        
        for content in contents:
            if content.content_type.lower() == 'announcement':
                title_text = content.title.lower() if content.title else ""
                desc_text = content.description.lower() if content.description else ""
                search_text = f"{title_text} {desc_text}"
                
                keywords_lower = announcement_keywords.lower()
                if keywords_lower in search_text:
                    matching_announcements.append(content)
        
        if not matching_announcements:
            return {"error": f"No announcements found matching '{announcement_keywords}'"}
        
        updated_count = 0
        for content in matching_announcements:
            if SchoolContentRepo.update(content.content_id, {"title": new_title}):
                updated_count += 1
        
        return {
            "success": True,
            "message": f"Updated title for {updated_count} announcement(s) matching '{announcement_keywords}'",
            "updated_count": updated_count,
            "new_title": new_title
        }
    except Exception as e:
        return {"error": str(e)}

def update_announcement_description(announcement_keywords: str, new_description: str) -> dict:
    """Update announcement description based on keywords"""
    try:
        contents = SchoolContentRepo.get_all()
        matching_announcements = []
        
        for content in contents:
            if content.content_type.lower() == 'announcement':
                title_text = content.title.lower() if content.title else ""
                desc_text = content.description.lower() if content.description else ""
                search_text = f"{title_text} {desc_text}"
                
                keywords_lower = announcement_keywords.lower()
                if keywords_lower in search_text:
                    matching_announcements.append(content)
        
        if not matching_announcements:
            return {"error": f"No announcements found matching '{announcement_keywords}'"}
        
        updated_count = 0
        for content in matching_announcements:
            if SchoolContentRepo.update(content.content_id, {"description": new_description}):
                updated_count += 1
        
        return {
            "success": True,
            "message": f"Updated description for {updated_count} announcement(s) matching '{announcement_keywords}'",
            "updated_count": updated_count,
            "new_description": new_description
        }
    except Exception as e:
        return {"error": str(e)}

def edit_announcement_details(announcement_keywords: str, new_title: str = "", new_description: str = "", new_class: str = "") -> dict:
    """Edit multiple announcement details at once"""
    try:
        contents = SchoolContentRepo.get_all()
        matching_announcements = []
        
        for content in contents:
            if content.content_type.lower() == 'announcement':
                title_text = content.title.lower() if content.title else ""
                desc_text = content.description.lower() if content.description else ""
                search_text = f"{title_text} {desc_text}"
                
                keywords_lower = announcement_keywords.lower()
                if keywords_lower in search_text:
                    matching_announcements.append(content)
        
        if not matching_announcements:
            return {"error": f"No announcements found matching '{announcement_keywords}'"}
        
        # Prepare update data
        update_data = {}
        if new_title.strip():
            update_data["title"] = new_title
        if new_description.strip():
            update_data["description"] = new_description
        if new_class.strip():
            update_data["class_name"] = new_class
        
        if not update_data:
            return {"error": "No valid updates provided"}
        
        updated_count = 0
        updated_details = []
        
        for content in matching_announcements:
            if SchoolContentRepo.update(content.content_id, update_data):
                updated_count += 1
                updated_details.append({
                    "id": content.content_id,
                    "old_title": content.title,
                    "updates": update_data
                })
        
        return {
            "success": True,
            "message": f"Updated {updated_count} announcement(s) matching '{announcement_keywords}'",
            "updated_count": updated_count,
            "updates_applied": update_data,
            "updated_announcements": updated_details
        }
    except Exception as e:
        return {"error": str(e)}

def get_announcement_details(announcement_keywords: str) -> dict:
    """Get detailed information about specific announcements"""
    try:
        contents = SchoolContentRepo.get_all()
        matching_announcements = []
        
        for content in contents:
            if content.content_type.lower() == 'announcement':
                title_text = content.title.lower() if content.title else ""
                desc_text = content.description.lower() if content.description else ""
                search_text = f"{title_text} {desc_text}"
                
                keywords_lower = announcement_keywords.lower()
                if keywords_lower in search_text:
                    matching_announcements.append(jsonable_encoder(content))
        
        if not matching_announcements:
            # Show available announcements
            all_announcements = [c for c in contents if c.content_type.lower() == 'announcement']
            announcement_list = [f"'{c.title}'" for c in all_announcements[:5]]
            
            return {
                "error": f"No announcements found matching '{announcement_keywords}'",
                "available_announcements": announcement_list,
                "total_announcements": len(all_announcements),
                "suggestion": "Try using keywords from the announcement title or description"
            }
        
        return {
            "matching_announcements": matching_announcements,
            "count": len(matching_announcements),
            "message": f"Found {len(matching_announcements)} announcement(s) matching '{announcement_keywords}'"
        }
    except Exception as e:
        return {"error": str(e)}
def update_notes_by_subject(subject: str, class_name: str = "", new_title: str = "", new_description: str = "") -> dict:
    """Update notes based on subject and optionally class name"""
    try:
        contents = SchoolContentRepo.get_all()
        matching_notes = []
        
        for content in contents:
            if (content.content_type.lower() in ['notes', 'note'] and 
                content.subject and content.subject.lower() == subject.lower()):
                if not class_name or content.class_name.lower() == class_name.lower():
                    matching_notes.append(content)
        
        if not matching_notes:
            # Show available notes
            all_notes = [c for c in contents if c.content_type.lower() in ['notes', 'note']]
            subjects = list(set([c.subject for c in all_notes if c.subject]))
            return {
                "error": f"No notes found for {subject}" + (f" in {class_name}" if class_name else ""),
                "available_subjects": subjects,
                "suggestion": f"Try one of these subjects: {', '.join(subjects[:5])}"
            }
        
        # Prepare update data
        update_data = {}
        if new_title.strip():
            update_data["title"] = new_title
        if new_description.strip():
            update_data["description"] = new_description
        
        if not update_data:
            return {"error": "No valid updates provided"}
        
        updated_count = 0
        updated_details = []
        
        for content in matching_notes:
            if SchoolContentRepo.update(content.content_id, update_data):
                updated_count += 1
                updated_details.append({
                    "id": content.content_id,
                    "old_title": content.title,
                    "subject": content.subject,
                    "class": content.class_name
                })
        
        return {
            "success": True,
            "message": f"Updated {updated_count} notes for {subject}" + (f" in {class_name}" if class_name else ""),
            "updated_count": updated_count,
            "updates_applied": update_data,
            "updated_notes": updated_details
        }
    except Exception as e:
        return {"error": str(e)}

def update_notes_by_keywords(keywords: str, new_title: str = "", new_description: str = "") -> dict:
    """Update notes based on keywords in title or description"""
    try:
        contents = SchoolContentRepo.get_all()
        matching_notes = []
        
        for content in contents:
            if content.content_type.lower() in ['notes', 'note']:
                title_text = content.title.lower() if content.title else ""
                desc_text = content.description.lower() if content.description else ""
                search_text = f"{title_text} {desc_text}"
                
                keywords_lower = keywords.lower()
                if keywords_lower in search_text:
                    matching_notes.append(content)
        
        if not matching_notes:
            return {"error": f"No notes found matching '{keywords}'"}
        
        # Prepare update data
        update_data = {}
        if new_title.strip():
            update_data["title"] = new_title
        if new_description.strip():
            update_data["description"] = new_description
        
        if not update_data:
            return {"error": "No valid updates provided"}
        
        updated_count = 0
        updated_details = []
        
        for content in matching_notes:
            if SchoolContentRepo.update(content.content_id, update_data):
                updated_count += 1
                updated_details.append({
                    "id": content.content_id,
                    "old_title": content.title,
                    "subject": content.subject,
                    "class": content.class_name
                })
        
        return {
            "success": True,
            "message": f"Updated {updated_count} notes matching '{keywords}'",
            "updated_count": updated_count,
            "updates_applied": update_data,
            "updated_notes": updated_details
        }
    except Exception as e:
        return {"error": str(e)}

def update_content_by_keywords(keywords: str, content_type: str = "", new_title: str = "", new_description: str = "") -> dict:
    """Update any content (homework, notes, announcements) based on keywords"""
    try:
        contents = SchoolContentRepo.get_all()
        matching_content = []
        
        for content in contents:
            # Filter by content type if specified
            if content_type and content.content_type.lower() != content_type.lower():
                continue
                
            title_text = content.title.lower() if content.title else ""
            desc_text = content.description.lower() if content.description else ""
            search_text = f"{title_text} {desc_text}"
            
            keywords_lower = keywords.lower()
            if keywords_lower in search_text:
                matching_content.append(content)
        
        if not matching_content:
            type_filter = f" {content_type}" if content_type else ""
            return {"error": f"No{type_filter} content found matching '{keywords}'"}
        
        # Prepare update data
        update_data = {}
        if new_title.strip():
            update_data["title"] = new_title
        if new_description.strip():
            update_data["description"] = new_description
        
        if not update_data:
            return {"error": "No valid updates provided"}
        
        updated_count = 0
        updated_details = []
        
        for content in matching_content:
            if SchoolContentRepo.update(content.content_id, update_data):
                updated_count += 1
                updated_details.append({
                    "id": content.content_id,
                    "old_title": content.title,
                    "content_type": content.content_type,
                    "subject": content.subject,
                    "class": content.class_name
                })
        
        return {
            "success": True,
            "message": f"Updated {updated_count} content items matching '{keywords}'",
            "updated_count": updated_count,
            "updates_applied": update_data,
            "updated_content": updated_details
        }
    except Exception as e:
        return {"error": str(e)}