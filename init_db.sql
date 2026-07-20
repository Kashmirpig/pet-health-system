-- =============================================
-- 宠物健康管理SaaS系统 - 数据库建表脚本
-- 数据库：pet_health
-- 说明：此脚本已与实际代码模型保持一致
-- =============================================

USE pet_health;

-- 1. 用户表
CREATE TABLE IF NOT EXISTS t_user (
    user_id     INT PRIMARY KEY AUTO_INCREMENT COMMENT '用户编号（PK）',
    username    VARCHAR(50)  NOT NULL UNIQUE COMMENT '用户名',
    password    VARCHAR(255) NOT NULL COMMENT '密码',
    role        VARCHAR(10)  DEFAULT 'user' COMMENT '角色：user=宠物主人, vet=兽医',
    license_no  VARCHAR(50)  COMMENT '兽医执业证书编号',
    email       VARCHAR(100) UNIQUE COMMENT '邮箱',
    phone       VARCHAR(20)  COMMENT '手机号',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 2. 宠物表
CREATE TABLE IF NOT EXISTS t_pet (
    pet_id      INT PRIMARY KEY AUTO_INCREMENT COMMENT '宠物编号（PK）',
    user_id     INT NOT NULL COMMENT '所属用户（FK → t_user.user_id）',
    pet_name    VARCHAR(50)  NOT NULL COMMENT '宠物名称',
    species     VARCHAR(20)  NOT NULL COMMENT '种类',
    breed       VARCHAR(50)  COMMENT '品种',
    age         INT COMMENT '年龄（兼容旧数据）',
    birth_date  DATE COMMENT '出生日期',
    gender      VARCHAR(4)   COMMENT '性别',
    weight      DECIMAL(5,2) COMMENT '体重(kg)',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (user_id) REFERENCES t_user(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='宠物表';

-- 3. 问诊表（须在病历表之前创建，病历表引用了本表外键）
CREATE TABLE IF NOT EXISTS t_consultation (
    consultation_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '问诊编号（PK）',
    pet_id          INT NOT NULL COMMENT '宠物编号（FK → t_pet.pet_id）',
    question        TEXT NOT NULL COMMENT '问题描述',
    answer          TEXT COMMENT '兽医回复',
    status          VARCHAR(10) NOT NULL DEFAULT 'pending' COMMENT 'pending=待回复 / replied=已回复',
    ask_time        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '提问时间',
    reply_time      DATETIME COMMENT '回复时间',
    FOREIGN KEY (pet_id) REFERENCES t_pet(pet_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='问诊表';

-- 4. 病历表
CREATE TABLE IF NOT EXISTS t_medical_record (
    record_id       INT PRIMARY KEY AUTO_INCREMENT COMMENT '病历编号（PK）',
    pet_id          INT NOT NULL COMMENT '宠物编号（FK → t_pet.pet_id）',
    consultation_id INT NULL COMMENT '关联问诊编号（FK → t_consultation.consultation_id）',
    diagnosis       TEXT COMMENT '诊断内容',
    treatment       TEXT COMMENT '治疗方案',
    visit_date      DATE NOT NULL COMMENT '就诊日期',
    vet_name        VARCHAR(50) COMMENT '兽医姓名',
    create_time     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (pet_id) REFERENCES t_pet(pet_id) ON DELETE CASCADE,
    FOREIGN KEY (consultation_id) REFERENCES t_consultation(consultation_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='病历表';

-- 5. 提醒表
CREATE TABLE IF NOT EXISTS t_reminder (
    reminder_id   INT PRIMARY KEY AUTO_INCREMENT COMMENT '提醒编号（PK）',
    pet_id        INT NOT NULL COMMENT '宠物编号（FK → t_pet.pet_id）',
    reminder_type VARCHAR(20) NOT NULL COMMENT '类型',
    reminder_time DATETIME NOT NULL COMMENT '提醒时间',
    description   VARCHAR(255) COMMENT '描述',
    is_completed  TINYINT(1) NOT NULL DEFAULT 0 COMMENT '0=未完成 / 1=已完成',
    create_time   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (pet_id) REFERENCES t_pet(pet_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='提醒表';

-- 验证
SHOW TABLES;
