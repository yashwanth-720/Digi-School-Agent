"""Enhanced service functions with new features"""
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
from models.data_model import SchoolContent
from models.enhanced_models import ContentFilter, ContentUpdate, NotificationRequest
from repos.school_repo import SchoolContentRepo
from fastapi.encoders import jsonable_encoder
from core.cache import cache_result, CacheManager
import json
import csv
import io

def create_bulk_content(contents: List[SchoolContent]) -> Dict[str, Any]:
    """Create multiple content items at once"""
    try:
        created_items = [jsonable_encoder(content) for content in SchoolContentRepo.create_many(contents)]
        from services.school_service import invalidate_cache
        invalidate_cache()
        
        return {
            "success": True,
            "created_count": len(created_items),
            "failed_count": 0,
            "created_items": created_items,
            "failed_items": []
        }
    except Exception as e:
        return {"error": str(e)}

def get_all_contents_paginated(
    skip: int = 0, 
    limit: int = 100,
    class_name: Optional[str] = None,
    subject: Optional[str] = None,
    content_type: Optional[str] = None,
    status: Optional[str] = None
) -> List[SchoolContent]:
    """Get contents with pagination and basic filters"""
    try:
        return jsonable_encoder(SchoolContentRepo.get_paginated(
            skip=skip,
            limit=limit,
            class_name=class_name,
            subject=subject,
            content_type=content_type,
            status=status,
        ))
    except Exception as e:
        return []

def advanced_search(filters: ContentFilter) -> Dict[str, Any]:
    """Advanced search with multiple filters"""
    try:
        contents = SchoolContentRepo.get_all()
        results = []
        
        for content in contents:
            # Apply all filters
            if filters.class_name and content.class_name.lower() != filters.class_name.lower():
                continue
            if filters.subject and (not content.subject or content.subject.lower() != filters.subject.lower()):
                continue
            if filters.content_type and content.content_type.lower() != filters.content_type.lower():
                continue
            if filters.teacher_id and content.teacher_id != filters.teacher_id:
                continue
            if filters.date_from and content.date_uploaded < filters.date_from:
                continue
            if filters.date_to and content.date_uploaded > filters.date_to:
                continue
            if filters.status and hasattr(content, 'status') and content.status != filters.status:
                continue
            if filters.priority and hasattr(content, 'priority') and content.priority != filters.priority:
                continue
            if filters.tags and hasattr(content, 'tags'):
                if not any(tag in content.tags for tag in filters.tags):
                    continue
            
            results.append(jsonable_encoder(content))
        
        return {
            "total_results": len(results),
            "filters_applied": jsonable_encoder(filters),
            "results": results
        }
    except Exception as e:
        return {"error": str(e)}

def update_content_enhanced(content_id: int, update_data: ContentUpdate) -> Optional[SchoolContent]:
    """Enhanced update with validation and versioning"""
    try:
        # Get existing content
        existing = SchoolContentRepo.get_by_id(content_id)
        if not existing:
            return None
        
        # Prepare update dict (only non-None values)
        update_dict = {}
        if update_data.title is not None:
            update_dict["title"] = update_data.title
        if update_data.description is not None:
            update_dict["description"] = update_data.description
        if update_data.status is not None:
            update_dict["status"] = update_data.status
        if update_data.priority is not None:
            update_dict["priority"] = update_data.priority
        if update_data.due_date is not None:
            update_dict["due_date"] = update_data.due_date
        if update_data.tags is not None:
            update_dict["tags"] = update_data.tags
        
        # Increment version
        if hasattr(existing, 'version'):
            update_dict["version"] = existing.version + 1
        
        return SchoolContentRepo.update(content_id, update_dict)
    except Exception as e:
        return None

def increment_views(content_id: int) -> bool:
    """Increment view count for content"""
    try:
        content = SchoolContentRepo.get_by_id(content_id)
        if content:
            views = getattr(content, 'views', 0) + 1
            SchoolContentRepo.update(content_id, {"views": views})
            return True
        return False
    except Exception as e:
        return False

def send_content_notification(notification: NotificationRequest) -> Dict[str, Any]:
    """Send notification about content (mock implementation)"""
    try:
        content = SchoolContentRepo.get_by_id(notification.content_id)
        if not content:
            return {"error": "Content not found"}
        
        # In production, integrate with email/SMS service
        notification_data = {
            "content_id": notification.content_id,
            "content_title": content.title,
            "recipient_type": notification.recipient_type,
            "message": notification.message or f"New {content.content_type}: {content.title}",
            "sent_at": datetime.now().isoformat(),
            "status": "sent"
        }
        
        # Mark as notified
        SchoolContentRepo.update(notification.content_id, {"parent_notified": True})
        
        return {
            "success": True,
            "notification": notification_data,
            "message": f"Notification sent to {notification.recipient_type}"
        }
    except Exception as e:
        return {"error": str(e)}

@cache_result(ttl_seconds=300, key_prefix="analytics")
def get_analytics_dashboard() -> Dict[str, Any]:
    """Get comprehensive analytics dashboard"""
    try:
        contents = SchoolContentRepo.get_all()
        
        # Basic metrics
        total_content = len(contents)
        total_views = sum(getattr(c, 'views', 0) for c in contents)
        
        # Content by type
        type_distribution = {}
        for content in contents:
            type_distribution[content.content_type] = type_distribution.get(content.content_type, 0) + 1
        
        # Content by status
        status_distribution = {}
        for content in contents:
            status = getattr(content, 'status', 'published')
            status_distribution[status] = status_distribution.get(status, 0) + 1
        
        # Content by priority
        priority_distribution = {}
        for content in contents:
            priority = getattr(content, 'priority', 'medium')
            priority_distribution[priority] = priority_distribution.get(priority, 0) + 1
        
        # Recent activity (last 7 days)
        recent_date = date.today() - timedelta(days=7)
        recent_content = [c for c in contents if c.date_uploaded >= recent_date]
        
        # Top teachers
        teacher_counts = {}
        for content in contents:
            teacher_counts[content.teacher_id] = teacher_counts.get(content.teacher_id, 0) + 1
        top_teachers = sorted(teacher_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        # Top classes
        class_counts = {}
        for content in contents:
            class_counts[content.class_name] = class_counts.get(content.class_name, 0) + 1
        top_classes = sorted(class_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        # Engagement metrics
        avg_views = total_views / max(total_content, 1)
        
        # Upcoming due dates
        upcoming_due = []
        today = date.today()
        for content in contents:
            if hasattr(content, 'due_date') and content.due_date:
                if content.due_date >= today:
                    upcoming_due.append({
                        "content_id": content.content_id,
                        "title": content.title,
                        "due_date": str(content.due_date),
                        "days_remaining": (content.due_date - today).days
                    })
        upcoming_due.sort(key=lambda x: x['days_remaining'])
        
        return {
            "total_content_count": total_content,
            "content_by_type": type_distribution,
            "content_by_status": status_distribution,
            "content_by_priority": priority_distribution,
            "overview": {
                "total_content": total_content,
                "total_views": total_views,
                "average_views_per_content": round(avg_views, 2),
                "recent_uploads_7_days": len(recent_content)
            },
            "distributions": {
                "by_type": type_distribution,
                "by_status": status_distribution,
                "by_priority": priority_distribution
            },
            "top_performers": {
                "teachers": [{"teacher_id": t[0], "content_count": t[1]} for t in top_teachers],
                "classes": [{"class_name": c[0], "content_count": c[1]} for c in top_classes]
            },
            "upcoming_deadlines": upcoming_due[:10],
            "insights": [
                f"Total content library: {total_content} items",
                f"Most active content type: {max(type_distribution, key=type_distribution.get) if type_distribution else 'N/A'}",
                f"Average engagement: {avg_views:.1f} views per content",
                f"Recent activity: {len(recent_content)} uploads in last 7 days"
            ]
        }
    except Exception as e:
        return {"error": str(e)}

def export_contents(format: str = "json") -> Dict[str, Any]:
    """Export all contents in specified format"""
    try:
        contents = SchoolContentRepo.get_all()
        contents_data = jsonable_encoder(contents)
        
        if format.lower() == "json":
            return {
                "format": "json",
                "count": len(contents_data),
                "data": contents_data
            }
        elif format.lower() == "csv":
            # Convert to CSV
            if not contents_data:
                return {"error": "No data to export"}
            
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=contents_data[0].keys())
            writer.writeheader()
            writer.writerows(contents_data)
            
            return {
                "format": "csv",
                "count": len(contents_data),
                "data": output.getvalue()
            }
        else:
            return {"error": f"Unsupported format: {format}"}
    except Exception as e:
        return {"error": str(e)}

def get_scheduled_content(days_ahead: int = 7) -> Dict[str, Any]:
    """Get content scheduled for upcoming days"""
    try:
        contents = SchoolContentRepo.get_all()
        today = date.today()
        end_date = today + timedelta(days=days_ahead)
        
        scheduled = []
        for content in contents:
            if hasattr(content, 'due_date') and content.due_date:
                if today <= content.due_date <= end_date:
                    scheduled.append({
                        **jsonable_encoder(content),
                        "days_until_due": (content.due_date - today).days
                    })
        
        scheduled.sort(key=lambda x: x['days_until_due'])
        
        return {
            "date_range": f"{today} to {end_date}",
            "scheduled_count": len(scheduled),
            "scheduled_content": scheduled
        }
    except Exception as e:
        return {"error": str(e)}

def get_content_by_tags(tags: List[str]) -> Dict[str, Any]:
    """Get content filtered by tags"""
    try:
        contents = SchoolContentRepo.get_all()
        matching = []
        
        for content in contents:
            if hasattr(content, 'tags') and content.tags:
                if any(tag in content.tags for tag in tags):
                    matching.append(jsonable_encoder(content))
        
        return {
            "tags_searched": tags,
            "matching_count": len(matching),
            "results": matching
        }
    except Exception as e:
        return {"error": str(e)}

def get_engagement_metrics() -> Dict[str, Any]:
    """Get detailed engagement metrics"""
    try:
        contents = SchoolContentRepo.get_all()
        
        # Calculate metrics
        total_views = sum(getattr(c, 'views', 0) for c in contents)
        total_content = len(contents)
        
        # Most viewed content
        viewed_contents = [(c, getattr(c, 'views', 0)) for c in contents]
        viewed_contents.sort(key=lambda x: x[1], reverse=True)
        top_viewed = [
            {
                "content_id": c[0].content_id,
                "title": c[0].title,
                "views": c[1],
                "content_type": c[0].content_type
            }
            for c in viewed_contents[:10]
        ]
        
        # Engagement by type
        type_engagement = {}
        for content in contents:
            ct = content.content_type
            if ct not in type_engagement:
                type_engagement[ct] = {"count": 0, "total_views": 0}
            type_engagement[ct]["count"] += 1
            type_engagement[ct]["total_views"] += getattr(content, 'views', 0)
        
        for ct in type_engagement:
            type_engagement[ct]["avg_views"] = round(
                type_engagement[ct]["total_views"] / type_engagement[ct]["count"], 2
            )
        
        return {
            "overall": {
                "total_content": total_content,
                "total_views": total_views,
                "average_views": round(total_views / max(total_content, 1), 2)
            },
            "top_viewed_content": top_viewed,
            "engagement_by_type": type_engagement
        }
    except Exception as e:
        return {"error": str(e)}
