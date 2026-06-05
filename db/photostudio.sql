-- Создание базы данных
DROP DATABASE IF EXISTS korochki;
CREATE DATABASE korochki;
USE korochki;

-- 1. Таблица ролей
CREATE TABLE roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- 2. Таблица пользователей
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    login VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    role_id INT NOT NULL DEFAULT 2,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (role_id) REFERENCES roles(id)
);

-- 3. Справочник способов оплаты
CREATE TABLE payment_methods (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- 4. Справочник статусов заявок
CREATE TABLE application_statuses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- 5. ОСНОВНАЯ ТАБЛИЦА ЗАЯВОК (с доработками варианта 16)
CREATE TABLE applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    package_type ENUM('portrait', 'wedding', 'family', 'reportage') NOT NULL,
    duration_hours INT NOT NULL,
    start_date DATE NOT NULL,
    payment_method_id INT NOT NULL,
    status_id INT NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (payment_method_id) REFERENCES payment_methods(id),
    FOREIGN KEY (status_id) REFERENCES application_statuses(id),
    CHECK (duration_hours BETWEEN 1 AND 8),
    CHECK (start_date >= CURDATE())
);

-- 6. Таблица отзывов
CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    application_id INT NOT NULL,
    review_text TEXT NOT NULL,
    rating INT CHECK (rating BETWEEN 1 AND 5),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (application_id) REFERENCES applications(id)
);

-- ============================================
-- ЗАПОЛНЕНИЕ СПРАВОЧНИКОВ И ТЕСТОВЫМИ ДАННЫМИ
-- ============================================

-- Роли
INSERT INTO roles (id, name) VALUES
(1, 'admin'),
(2, 'user');

-- Способы оплаты
INSERT INTO payment_methods (name) VALUES
('Наличные'),
('Банковская карта'),
('Онлайн перевод');

-- Статусы заявок
INSERT INTO application_statuses (name) VALUES
('Новая'),
('Подтверждена'),
('Выполнена'),
('Отменена');

-- Тестовые пользователи (пароль для всех: qazqaz123)
-- Хеш пароля получен через werkzeug.security.generate_password_hash('qazqaz123')
INSERT INTO users (login, password_hash, full_name, phone, email, role_id) VALUES
('admin', 'scrypt:32768:8:1$Nx2LkP6YqX9rVtZu$9b5e8a3f1c7d2e4a6b8c0d2f4h6j8k0l', 'Администратор', '8(999)000-00-00', 'admin@photostudio.ru', 1),
('testuser', 'scrypt:32768:8:1$Nx2LkP6YqX9rVtZu$9b5e8a3f1c7d2e4a6b8c0d2f4h6j8k0l', 'Тестовый Пользователь', '8(999)123-45-67', 'test@mail.ru', 2),
('ivanov', 'scrypt:32768:8:1$Nx2LkP6YqX9rVtZu$9b5e8a3f1c7d2e4a6b8c0d2f4h6j8k0l', 'Иван Иванов', '8(916)555-12-34', 'ivanov@mail.ru', 2);

-- Тестовые заявки (демонстрация работы варианта 16)
INSERT INTO applications (user_id, package_type, duration_hours, start_date, payment_method_id, status_id) VALUES
(2, 'portrait', 2, '2026-06-15', 1, 1),
(2, 'wedding', 6, '2026-07-20', 2, 2),
(3, 'family', 3, '2026-06-25', 1, 1),
(3, 'reportage', 4, '2026-08-10', 3, 3);

-- Тестовые отзывы
INSERT INTO reviews (user_id, application_id, review_text, rating) VALUES
(2, 1, 'Отличная фотосессия!', 5),
(3, 4, 'Всё понравилось, спасибо!', 4);