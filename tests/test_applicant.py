import pytest
from fastapi import status


class TestCriticalApplicant:
    """ТЕСТ 4: Создание профиля абитуриента - ключевой бизнес-процесс"""

    async def test_create_applicant_profile(self, client, db_session, test_user):
        """4. Создание профиля абитуриента после регистрации"""
        # Для этого теста нужен авторизованный пользователь
        # Сначала логинимся
        login_response = client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })

        # Создаем профиль абитуриента
        response = client.post("/applicants/", json={
            "user_id": test_user.id,
            "last_name": "Иванов",
            "first_name": "Петр",
            "patronymic": "Сергеевич",
            "phone": "+79161234567",
            "address": "Москва, ул. Ленина, 1",
            "birth_date": "2000-05-15"
        })

        # Проверяем успешное создание
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()

        # Критические поля профиля
        assert data["last_name"] == "Иванов"
        assert data["first_name"] == "Петр"
        assert data["user_id"] == test_user.id
        assert data["phone"] == "+79161234567"

        print("ТЕСТ 4 ПРОЙДЕН: Профиль абитуриента создается корректно")