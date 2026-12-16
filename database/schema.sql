-- Generated on 2026-12-08 from the current Ptaktika database.
-- Empty schema only; full rows are supplied in Ptaktika_backup.sql.

SET FOREIGN_KEY_CHECKS=0;
DROP TABLE IF EXISTS role_permission;
DROP TABLE IF EXISTS users_roles;
DROP TABLE IF EXISTS users_menu_items;
DROP TABLE IF EXISTS cart;
DROP TABLE IF EXISTS users_sessions;
DROP TABLE IF EXISTS permission;
DROP TABLE IF EXISTS menu_items;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS roles;
DROP TABLE IF EXISTS users;

CREATE TABLE roles (
  role_id INT NOT NULL AUTO_INCREMENT,
  role_name VARCHAR(255) NOT NULL,
  PRIMARY KEY (role_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE users (
  user_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_first_name VARCHAR(255) NOT NULL,
  user_last_name VARCHAR(255) NOT NULL,
  user_login VARCHAR(255) NOT NULL,
  user_email VARCHAR(255) NOT NULL,
  user_password_hash VARCHAR(255) NOT NULL,
  PRIMARY KEY (user_id),
  UNIQUE KEY user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE menu_items (
  menu_item_id INT NOT NULL AUTO_INCREMENT,
  menu_item_name VARCHAR(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  menu_item_link VARCHAR(256) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  menu_item_order INT DEFAULT NULL,
  menu_item_parent_id INT DEFAULT NULL,
  icon_name VARCHAR(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  menu_item_is_hidden TINYINT(1) DEFAULT 0,
  menu_item_description VARCHAR(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  menu_item_sidebar_hidden TINYINT(1) DEFAULT NULL,
  PRIMARY KEY (menu_item_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE products (
  product_id INT NOT NULL AUTO_INCREMENT,
  product_name VARCHAR(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  product_description VARCHAR(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  product_category VARCHAR(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  product_price DECIMAL(10,2) NOT NULL,
  product_stock INT NOT NULL DEFAULT 0,
  product_is_available TINYINT(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE permission (
  permission_id INT NOT NULL AUTO_INCREMENT,
  permission_name VARCHAR(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (permission_id),
  UNIQUE KEY permission_name (permission_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE users_sessions (
  user_session_id VARCHAR(255) NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  expires_at TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (user_session_id,user_id),
  UNIQUE KEY user_session_id (user_session_id),
  KEY user_id (user_id),
  CONSTRAINT users_sessions_ibfk_1 FOREIGN KEY (user_id) REFERENCES users(user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE users_menu_items (
  user_id BIGINT UNSIGNED NOT NULL,
  menu_item_id INT NOT NULL,
  PRIMARY KEY (user_id,menu_item_id),
  KEY users_menu_items_menu_item_fk (menu_item_id),
  CONSTRAINT users_menu_items_menu_item_fk FOREIGN KEY (menu_item_id) REFERENCES menu_items(menu_item_id) ON DELETE CASCADE,
  CONSTRAINT users_menu_items_user_fk FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE users_roles (
  user_id BIGINT UNSIGNED NOT NULL,
  role_id INT NOT NULL,
  PRIMARY KEY (user_id,role_id),
  KEY users_roles_role_fk (role_id),
  CONSTRAINT users_roles_role_fk FOREIGN KEY (role_id) REFERENCES roles(role_id) ON DELETE CASCADE,
  CONSTRAINT users_roles_user_fk FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE role_permission (
  role_id INT NOT NULL,
  permission_id INT NOT NULL,
  PRIMARY KEY (role_id,permission_id),
  KEY role_permission_permission_fk (permission_id),
  CONSTRAINT role_permission_permission_fk FOREIGN KEY (permission_id) REFERENCES permission(permission_id) ON DELETE CASCADE,
  CONSTRAINT role_permission_role_fk FOREIGN KEY (role_id) REFERENCES roles(role_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE cart (
  cart_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  product_id INT NOT NULL,
  count INT NOT NULL DEFAULT 1,
  PRIMARY KEY (cart_id),
  UNIQUE KEY cart_user_product_unique (user_id,product_id),
  KEY cart_product_fk (product_id),
  CONSTRAINT cart_product_fk FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE,
  CONSTRAINT cart_user_fk FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE vacancies (
  vacancy_id INT NOT NULL AUTO_INCREMENT,
  vacancy_title VARCHAR(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  vacancy_description TEXT COLLATE utf8mb4_unicode_ci NOT NULL,
  vacancy_topic VARCHAR(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  vacancy_salary_min DECIMAL(10,2) DEFAULT NULL,
  vacancy_salary_max DECIMAL(10,2) DEFAULT NULL,
  vacancy_location VARCHAR(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  vacancy_is_archived TINYINT(1) NOT NULL DEFAULT 0,
  vacancy_created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  vacancy_updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (vacancy_id),
  KEY vacancies_topic_idx (vacancy_topic),
  KEY vacancies_archived_created_idx (vacancy_is_archived,vacancy_created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS=1;
