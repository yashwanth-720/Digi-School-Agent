from datetime import date, datetime
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from enum import Enum

class ContentType(str, Enum):
    HOMEWORK = "homework"
    NOTES = "notes"
    ANNOUNCEMENT = "announcement"
    ASSIGNMENT = "assignment"
    EXAM = "exam"
    EVENT = "event"

class ContentStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class SchoolContent(BaseModel):
    content_id: Optional[int] = None
    teacher_id: str 
    class_name: str  
    subject: Optional[str] = None 
    date_uploaded: date = Field(default_factory=date.today)
    content_type: str 
    title: str  
    description: Optional[str] = None  
    attachment_urls: Optional[List[str]] = []
    status: str = ContentStatus.PUBLISHED.value
    priority: str = Priority.MEDIUM.value
    due_date: Optional[date] = None
    tags: Optional[List[str]] = []
    version: int = 1
    parent_notified: bool = False
    views: int = 0
    
    @validator('title')
    def title_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Title cannot be empty')
        return v.strip()
    
    @validator('content_type')
    def validate_content_type(cls, v):
        allowed = [ct.value for ct in ContentType]
        if v.lower() not in allowed:
            raise ValueError(f'Content type must be one of {allowed}')
        return v.lower()

class TeacherProfile(BaseModel):
    teacher_id: str
    name: str
    subject_specialization: str
    department: str
    email: Optional[str] = None
    phone: Optional[str] = None
    is_active: bool = True
    joined_date: date = Field(default_factory=date.today)
    
    @validator('email')
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v

class BulkContentCreate(BaseModel):
    contents: List[SchoolContent]

class BulkDeleteRequest(BaseModel):
    content_ids: List[int] = Field(..., min_items=1, max_items=100)
    
class ContentFilter(BaseModel):
    class_name: Optional[str] = None
    subject: Optional[str] = None
    content_type: Optional[str] = None
    teacher_id: Optional[str] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    tags: Optional[List[str]] = None

class ContentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    due_date: Optional[date] = None
    tags: Optional[List[str]] = None

class NotificationRequest(BaseModel):
    content_id: int
    recipient_type: str  # "parents", "students", "teachers"
    message: Optional[str] = None

class AnalyticsRequest(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    group_by: Optional[str] = "day"  # day, week, month
    metrics: Optional[List[str]] = ["uploads", "views", "engagement"]
