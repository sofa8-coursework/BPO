import pytest
from fastapi import status


class TestCriticalAuth:
    """ТЕСТ 1: Критическая проверка регистрации и входа пользователя"""

    def test_user_registration_success(self, client, db_session):
        """1. Регистрация нового пользователя - самый важный тест!"""
        response = client.post("/auth/register/user", json={
            "email": "newuser@university.ru",
            "password": "SecurePass123!",
            "role": "applicant"
        })

        # Проверяем успешную регистрацию
        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Критические проверки
        assert data["email"] == "newuser@university.ru"
        assert data["role"] == "applicant"
        assert data["is_active"] is True
        assert "id" in data  # Должен быть присвоен ID
        print("ТЕСТ 1 ПРОЙДЕН: Регистрация пользователя работает корректно")

    def test_user_login_and_auth_flow(self, client, test_user):
        """2. Полный цикл аутентификации: вход → проверка токена → выход"""
        print("\n🔐 Тестируем полный цикл аутентификации...")

        # 1. Вход в систему
        print("  1. Вход пользователя...")
        login_response = client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "testpassword123"
        })

        assert login_response.status_code == 200, f"Ошибка входа: {login_response.status_code}"
        assert "access_token" in login_response.cookies, "Токен не установлен в cookies"
        print(f"    ✅ Установлен токен: {login_response.cookies.get('access_token')[:20]}...")

        # 2. Проверка доступа
        print("  2. Проверка доступа к /auth/me...")
        me_response = client.get("/auth/me")
        assert me_response.status_code == 200, "Нет доступа после входа"
        me_data = me_response.json()
        assert me_data["email"] == "test@example.com"
        print(f"    ✅ Пользователь авторизован: {me_data['email']}")

        # 3. Выход из системы
        print("  3. Выход из системы...")
        logout_response = client.post("/auth/logout")
        assert logout_response.status_code == 200, "Ошибка выхода"

        # Проверяем, что cookie удалена
        cookie_removed = "access_token" not in logout_response.cookies

        # Или cookie установлена как пустая
        if "access_token" in logout_response.cookies:
            cookie_value = logout_response.cookies.get("access_token")
            cookie_removed = cookie_value == ""

        assert cookie_removed, "Cookie access_token не была удалена"
        print("    ✅ Токен удален из cookies")

        # 4. Проверка, что доступ запрещен после выхода
        print("  4. Проверка доступа после выхода...")
        me_after_logout = client.get("/auth/me")
        assert me_after_logout.status_code == 401, "Доступ не запрещен после выхода"
        print("    ✅ Доступ запрещен (как и должно быть)")

        print("✅ ТЕСТ 2 ПРОЙДЕН: Полный цикл аутентификации работает корректно")


    def test_prevent_duplicate_registration(self, client, test_user):
        """3. Защита от дубликатов email - критично для безопасности"""
        # Пытаемся зарегистрировать пользователя с уже существующим email
        response = client.post("/auth/register/user", json={
            "email": "test@example.com",  # Уже существует!
            "password": "AnotherPassword123",
            "role": "applicant"
        })

        # Должна быть ошибка 400
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "already exists" in response.json()["detail"].lower()
        print("ТЕСТ 3 ПРОЙДЕН: Защита от дубликатов email работает")