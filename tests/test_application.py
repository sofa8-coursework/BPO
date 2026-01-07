# tests/test_application.py
import pytest
from fastapi import status
from unittest.mock import patch
from datetime import datetime


class TestCriticalApplication:
    """ТЕСТ 5: Создание заявления - основной функционал системы"""

    async def test_create_application_flow(self, client, db_session, test_user, test_status, test_program):
        """5. Полный flow: пользователь → абитуриент → заявление"""

        # 1. Логинимся
        client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })

        # 2. Создаем абитуриента
        from app.db.models import Applicant
        applicant = Applicant(
            user_id=test_user.id,
            last_name="Петров",
            first_name="Иван"
        )
        db_session.add(applicant)
        await db_session.commit()
        await db_session.refresh(applicant)

        # 3. Создаем заявление (самый важный тест!)
        # Мокаем генерацию номера заявления, чтобы он был предсказуемым
        current_year = datetime.now().year

        response = client.post("/applications/", json={
            "applicant_id": applicant.id,
            "program_id": test_program.id,
            "status_id": test_status.id,
            "priority": 1,
            "exam_score": 85.5
        })

        # Проверяем успешное создание
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()

        # Критические проверки заявления
        assert "application_number" in data
        assert data["application_number"].startswith(f"APP-{current_year}-")
        assert data["applicant_id"] == applicant.id
        assert data["program_id"] == test_program.id
        assert data["status_id"] == test_status.id
        assert data["exam_score"] == 85.5
        assert "id" in data
        assert "created_at" in data

        print("✅ ТЕСТ 5 ПРОЙДЕН: Заявление создается с корректным номером и данными")
        print(f"   Номер заявления: {data['application_number']}")
        print(f"   ID абитуриента: {data['applicant_id']}")
        print(f"   ID программы: {data['program_id']}")