CREATE DATABASE IF NOT EXISTS synthetic_contact_test CHARACTER SET utf8mb4;
CREATE TABLE IF NOT EXISTS synthetic_contact_test.fixture_contact (
  id CHAR(36) PRIMARY KEY, name VARCHAR(48) NOT NULL, phone VARCHAR(16) NOT NULL,
  email VARCHAR(80) NOT NULL, created_at DATETIME(6) NOT NULL,
  INDEX fixture_contact_recent (created_at, id)
);
