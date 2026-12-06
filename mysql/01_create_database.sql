-- =============================================================
-- MSME CreditLens — 01 Create Database
-- Target: MySQL 8.x
-- Run as: a user with CREATE privilege (e.g. root in Workbench)
-- =============================================================

DROP DATABASE IF EXISTS msme_creditlens;
CREATE DATABASE msme_creditlens
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE msme_creditlens;

SELECT 'Database msme_creditlens created' AS status;
