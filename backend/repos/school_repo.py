from typing import List, Optional
from models.data_model import SchoolContent, TeacherProfile
from core.sqlite_db import db

class SchoolContentRepo:

    def create(content: SchoolContent) -> SchoolContent:
        content_id = db.insert_content(content)
        content.content_id = content_id
        return content

    def create_many(contents: List[SchoolContent]) -> List[SchoolContent]:
        return db.insert_contents(contents)


    def get_all() -> List[SchoolContent]:
        return db.get_all_contents()

    def get_paginated(
        skip: int,
        limit: int,
        class_name: Optional[str] = None,
        subject: Optional[str] = None,
        content_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[SchoolContent]:
        return db.get_contents_paginated(skip, limit, class_name, subject, content_type, status)


    def get_by_id(content_id: int) -> Optional[SchoolContent]:
        return db.get_content_by_id(content_id)


    def update(content_id: int, update_data: dict) -> Optional[SchoolContent]:
        return db.update_content(content_id, update_data)


    def delete(content_id: int) -> bool:
        return db.delete_content(content_id)

class TeacherRepo:

    def create(teacher: TeacherProfile) -> TeacherProfile:
        db.insert_teacher(teacher)
        return teacher

    def get_all() -> List[TeacherProfile]:
        return db.get_all_teachers()

    def get_by_id(teacher_id: str) -> Optional[TeacherProfile]:
        return db.get_teacher_by_id(teacher_id)
