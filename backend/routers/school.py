from fastapi import APIRouter, HTTPException, Query, Depends, Request
from typing import List, Optional
from models.data_model import SchoolContent, TeacherProfile
from models.enhanced_models import ContentFilter, ContentUpdate, BulkContentCreate, BulkDeleteRequest, NotificationRequest
from services import school_service
from core.security import rate_limit, validate_input
from core.cache import CacheManager
import logging


logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/", response_model=SchoolContent)
@rate_limit(max_requests=50, window_seconds=60)
async def create_content(content: SchoolContent, request: Request):
    """Create a single content item"""
    try:
        result = school_service.create_content(content)
        CacheManager.invalidate_pattern("content")
        return result
    except Exception as e:
        logger.error(f"Error creating content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/bulk", response_model=dict)
@rate_limit(max_requests=10, window_seconds=60)
async def create_bulk_content(bulk_data: BulkContentCreate, request: Request):
    """Create multiple content items at once"""
    try:
        results = school_service.create_bulk_content(bulk_data.contents)
        CacheManager.invalidate_pattern("content")
        return results
    except Exception as e:
        logger.error(f"Error creating bulk content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/bulk/delete", response_model=dict)
@rate_limit(max_requests=20, window_seconds=60)
async def delete_bulk_content(request_data: BulkDeleteRequest, request: Request):
    """Delete multiple content records in one validated operation."""
    deleted = []
    failed = []
    for content_id in request_data.content_ids:
        if school_service.delete_content(content_id):
            deleted.append(content_id)
        else:
            failed.append(content_id)
    CacheManager.invalidate_pattern("content")
    return {
        "deleted_count": len(deleted),
        "deleted_ids": deleted,
        "failed_ids": failed,
    }

@router.get("/", response_model=List[SchoolContent])
@rate_limit(max_requests=100, window_seconds=60)
async def get_all_contents(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    class_name: Optional[str] = None,
    subject: Optional[str] = None,
    content_type: Optional[str] = None,
    status: Optional[str] = None
):
    """Get all contents with pagination and filters"""
    try:
        return school_service.get_all_contents_paginated(
            skip=skip, 
            limit=limit,
            class_name=class_name,
            subject=subject,
            content_type=content_type,
            status=status
        )
    except Exception as e:
        logger.error(f"Error fetching contents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/search", response_model=dict)
@rate_limit(max_requests=100, window_seconds=60)
async def search_contents(filters: ContentFilter, request: Request):
    """Advanced search with multiple filters"""
    try:
        return school_service.advanced_search(filters)
    except Exception as e:
        logger.error(f"Error searching contents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{content_id}", response_model=SchoolContent)
async def get_content(content_id: int):
    """Get a specific content by ID"""
    content = school_service.get_content_by_id(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    # Increment view count
    school_service.increment_views(content_id)
    return content

@router.put("/{content_id}", response_model=SchoolContent)
@rate_limit(max_requests=50, window_seconds=60)
async def update_content(content_id: int, update_data: ContentUpdate, request: Request):
    """Update a content item"""
    updated = school_service.update_content_enhanced(content_id, update_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Content not found")
    CacheManager.invalidate_pattern(f"content:{content_id}")
    return updated

@router.delete("/{content_id}")
@rate_limit(max_requests=30, window_seconds=60)
async def delete_content(content_id: int, request: Request):
    """Delete a content item"""
    deleted = school_service.delete_content(content_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Content not found")
    CacheManager.invalidate_pattern(f"content:{content_id}")
    return {"message": "Content deleted successfully"}

@router.post("/notify", response_model=dict)
@rate_limit(max_requests=20, window_seconds=60)
async def send_notification(notification: NotificationRequest, request: Request):
    """Send notification about content"""
    try:
        return school_service.send_content_notification(notification)
    except Exception as e:
        logger.error(f"Error sending notification: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/analytics/dashboard", response_model=dict)
async def get_analytics_dashboard():
    """Get comprehensive analytics dashboard"""
    try:
        return school_service.get_analytics_dashboard()
    except Exception as e:
        logger.error(f"Error fetching analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/export/{format}", response_model=dict)
async def export_contents(format: str = "json"):
    """Export all contents in specified format (json, csv)"""
    try:
        return school_service.export_contents(format)
    except Exception as e:
        logger.error(f"Error exporting contents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/teachers/all", response_model=List[TeacherProfile])
async def get_all_teachers():
    """Get all teacher profiles"""
    try:
        return school_service.get_all_teacher_profiles()
    except Exception as e:
        logger.error(f"Error fetching teachers: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/teachers", response_model=dict)
async def create_teacher(teacher: TeacherProfile):
    """Create or update teacher profile"""
    try:
        return school_service.create_teacher_profile(teacher)
    except Exception as e:
        logger.error(f"Error creating teacher: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/scheduled/upcoming", response_model=dict)
async def get_scheduled_contents(days: int = Query(7, ge=1, le=30)):
    """Get upcoming scheduled content by due date"""
    try:
        return school_service.get_scheduled_content(days)
    except Exception as e:
        logger.error(f"Error fetching scheduled contents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

