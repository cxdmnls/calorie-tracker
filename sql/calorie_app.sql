SET NAMES utf8mb4;

DROP DATABASE IF EXISTS calorie_tracker;
CREATE DATABASE calorie_tracker
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;
USE calorie_tracker;

-- 1. 数据表设计
CREATE TABLE Users (
  UserID INT AUTO_INCREMENT PRIMARY KEY,
  Username VARCHAR(50) NOT NULL UNIQUE,
  PasswordHash VARCHAR(255) NULL,
  Gender VARCHAR(10) NOT NULL DEFAULT '男',
  Age INT NOT NULL DEFAULT 25,
  HeightCm DECIMAL(6,2) NOT NULL DEFAULT 170.00,
  WeightKg DECIMAL(6,2) NOT NULL DEFAULT 65.00,
  ActivityFactor DECIMAL(4,2) NOT NULL DEFAULT 1.40,
  TargetIntakeCalories DECIMAL(10,2) NOT NULL DEFAULT 1800.00,
  TargetExerciseCalories DECIMAL(10,2) NOT NULL DEFAULT 300.00
) ENGINE=InnoDB;

CREATE TABLE FoodDictionary (
  FoodID INT AUTO_INCREMENT PRIMARY KEY,
  FoodName VARCHAR(100) NOT NULL,
  FoodCategory VARCHAR(30) NOT NULL,
  CaloriesPer100g DECIMAL(10,2) NOT NULL,
  ProteinPer100g DECIMAL(10,2) NULL,
  CarbsPer100g DECIMAL(10,2) NULL,
  FatPer100g DECIMAL(10,2) NULL,
  IsSystem TINYINT NOT NULL DEFAULT 1,
  OwnerUserID INT NULL,
  CONSTRAINT fk_food_owner
    FOREIGN KEY (OwnerUserID) REFERENCES Users(UserID)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  INDEX idx_food_category (FoodCategory)
) ENGINE=InnoDB;

CREATE TABLE ExerciseDictionary (
  ExerciseID INT AUTO_INCREMENT PRIMARY KEY,
  ExerciseName VARCHAR(100) NOT NULL,
  CaloriesPerMinute DECIMAL(10,2) NOT NULL,
  IsSystem TINYINT NOT NULL DEFAULT 1,
  OwnerUserID INT NULL,
  CONSTRAINT fk_exercise_owner
    FOREIGN KEY (OwnerUserID) REFERENCES Users(UserID)
    ON DELETE CASCADE
    ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE DietLog (
  LogID INT AUTO_INCREMENT PRIMARY KEY,
  UserID INT NOT NULL,
  FoodID INT NOT NULL,
  WeightGrams DECIMAL(10,2) NOT NULL,
  TotalFoodCalories DECIMAL(10,2) NOT NULL DEFAULT 0,
  LogDate DATE NOT NULL,
  CONSTRAINT chk_dietlog_weight
    CHECK (WeightGrams > 0 AND WeightGrams < 5000),
  CONSTRAINT fk_dietlog_user
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  CONSTRAINT fk_dietlog_food
    FOREIGN KEY (FoodID) REFERENCES FoodDictionary(FoodID)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  INDEX idx_dietlog_user_date (UserID, LogDate),
  INDEX idx_dietlog_food (FoodID)
) ENGINE=InnoDB;

CREATE TABLE DailySummary (
  SummaryID INT AUTO_INCREMENT PRIMARY KEY,
  UserID INT NOT NULL,
  LogDate DATE NOT NULL,
  TotalIntakeCalories DECIMAL(10,2) NOT NULL DEFAULT 0,
  TotalExerciseCalories DECIMAL(10,2) NOT NULL DEFAULT 0,
  CONSTRAINT fk_summary_user
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  CONSTRAINT uk_summary_user_date UNIQUE (UserID, LogDate)
) ENGINE=InnoDB;

CREATE TABLE ExerciseLog (
  ExerciseLogID INT AUTO_INCREMENT PRIMARY KEY,
  UserID INT NOT NULL,
  ExerciseID INT NOT NULL,
  DurationMinutes DECIMAL(10,2) NOT NULL,
  TotalExerciseCalories DECIMAL(10,2) NOT NULL DEFAULT 0,
  LogDate DATE NOT NULL,
  CONSTRAINT chk_exerciselog_duration
    CHECK (DurationMinutes > 0 AND DurationMinutes < 1440),
  CONSTRAINT fk_exerciselog_user
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  CONSTRAINT fk_exerciselog_exercise
    FOREIGN KEY (ExerciseID) REFERENCES ExerciseDictionary(ExerciseID)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  INDEX idx_exerciselog_user_date (UserID, LogDate),
  INDEX idx_exerciselog_exercise (ExerciseID)
) ENGINE=InnoDB;

CREATE TABLE AiAdvicePlan (
  PlanID INT AUTO_INCREMENT PRIMARY KEY,
  UserID INT NOT NULL,
  UserQuestion TEXT NOT NULL,
  AiReply TEXT NOT NULL,
  PlanTitle VARCHAR(120) NOT NULL,
  CreatedAt DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_ai_plan_user
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  INDEX idx_ai_plan_user_time (UserID, CreatedAt)
) ENGINE=InnoDB;

CREATE TABLE AiPlanTask (
  TaskID INT AUTO_INCREMENT PRIMARY KEY,
  PlanID INT NOT NULL,
  UserID INT NOT NULL,
  TaskTitle VARCHAR(160) NOT NULL,
  TaskDetail VARCHAR(500) NULL,
  TaskType VARCHAR(20) NOT NULL DEFAULT 'manual',
  TargetMacro VARCHAR(20) NULL,
  TargetValue DECIMAL(10,2) NULL,
  Unit VARCHAR(20) NULL,
  SortOrder INT NOT NULL DEFAULT 0,
  IsCompleted TINYINT NOT NULL DEFAULT 0,
  CompletedAt DATETIME NULL,
  AutoCompletedAt DATETIME NULL,
  CONSTRAINT fk_ai_task_plan
    FOREIGN KEY (PlanID) REFERENCES AiAdvicePlan(PlanID)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  CONSTRAINT fk_ai_task_user
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  INDEX idx_ai_task_plan_order (PlanID, SortOrder),
  INDEX idx_ai_task_user (UserID)
) ENGINE=InnoDB;

-- 2. 触发器控制下的添加操作
-- BEFORE INSERT 触发器用于校验 WeightGrams，并自动计算 TotalFoodCalories。
DELIMITER $$

CREATE TRIGGER trg_dietlog_before_insert
BEFORE INSERT ON DietLog
FOR EACH ROW
BEGIN
  DECLARE v_CaloriesPer100g DECIMAL(10,2);

  IF NEW.WeightGrams <= 0 OR NEW.WeightGrams >= 5000 THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = '饮食重量必须大于 0 且小于 5000 克';
  END IF;

  SELECT CaloriesPer100g
    INTO v_CaloriesPer100g
    FROM FoodDictionary
   WHERE FoodID = NEW.FoodID;

  SET NEW.TotalFoodCalories = ROUND(NEW.WeightGrams * v_CaloriesPer100g / 100, 2);
END$$

CREATE TRIGGER trg_exerciselog_before_insert
BEFORE INSERT ON ExerciseLog
FOR EACH ROW
BEGIN
  DECLARE v_CaloriesPerMinute DECIMAL(10,2);

  IF NEW.DurationMinutes <= 0 OR NEW.DurationMinutes >= 1440 THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = '运动时长必须大于 0 且小于 1440 分钟';
  END IF;

  SELECT CaloriesPerMinute
    INTO v_CaloriesPerMinute
    FROM ExerciseDictionary
   WHERE ExerciseID = NEW.ExerciseID;

  SET NEW.TotalExerciseCalories = ROUND(NEW.DurationMinutes * v_CaloriesPerMinute, 2);
END$$

-- 3. 存储过程控制下的更新操作
-- 该过程关联 DietLog 和 FoodDictionary，重新计算热量，并同步 DailySummary。
CREATE PROCEDURE UpdateDietLogWeight(
  IN p_LogID INT,
  IN p_NewWeightGrams DECIMAL(10,2)
)
BEGIN
  DECLARE v_UserID INT;
  DECLARE v_FoodID INT;
  DECLARE v_LogDate DATE;
  DECLARE v_OldTotal DECIMAL(10,2);
  DECLARE v_NewTotal DECIMAL(10,2);
  DECLARE v_CaloriesPer100g DECIMAL(10,2);
  DECLARE v_NotFound BOOLEAN DEFAULT FALSE;

  DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_NotFound = TRUE;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    RESIGNAL;
  END;

  IF p_NewWeightGrams <= 0 OR p_NewWeightGrams >= 5000 THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = '饮食重量必须大于 0 且小于 5000 克';
  END IF;

  START TRANSACTION;

  SELECT d.UserID, d.FoodID, d.LogDate, d.TotalFoodCalories, f.CaloriesPer100g
    INTO v_UserID, v_FoodID, v_LogDate, v_OldTotal, v_CaloriesPer100g
    FROM DietLog AS d
    INNER JOIN FoodDictionary AS f ON d.FoodID = f.FoodID
   WHERE d.LogID = p_LogID
   FOR UPDATE;

  IF v_NotFound THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = '未找到对应的饮食记录';
  END IF;

  SET v_NewTotal = ROUND(p_NewWeightGrams * v_CaloriesPer100g / 100, 2);

  UPDATE DietLog
     SET WeightGrams = p_NewWeightGrams,
         TotalFoodCalories = v_NewTotal
   WHERE LogID = p_LogID;

  INSERT INTO DailySummary (UserID, LogDate, TotalIntakeCalories)
  VALUES (v_UserID, v_LogDate, v_NewTotal)
  ON DUPLICATE KEY UPDATE
    TotalIntakeCalories = TotalIntakeCalories + (v_NewTotal - v_OldTotal);

  COMMIT;
END$$

DELIMITER ;

-- 4. 含有视图的查询操作
DROP VIEW IF EXISTS UserDailyDietView;
CREATE VIEW UserDailyDietView AS
SELECT
  u.UserID,
  u.Username,
  d.LogID,
  d.LogDate,
  f.FoodCategory,
  f.FoodName,
  d.WeightGrams,
  d.TotalFoodCalories
FROM Users AS u
INNER JOIN DietLog AS d ON u.UserID = d.UserID
INNER JOIN FoodDictionary AS f ON d.FoodID = f.FoodID;

-- 初始化测试与演示数据。
INSERT INTO Users (Username) VALUES
('小明'),
('小红');

UPDATE Users
   SET Gender = '男',
       Age = 24,
       HeightCm = 175.00,
       WeightKg = 70.00,
       ActivityFactor = 1.45,
       TargetIntakeCalories = 1850.00,
       TargetExerciseCalories = 320.00
 WHERE UserID = 1;

UPDATE Users
   SET Gender = '女',
       Age = 23,
       HeightCm = 164.00,
       WeightKg = 54.00,
       ActivityFactor = 1.35,
       TargetIntakeCalories = 1600.00,
       TargetExerciseCalories = 260.00
 WHERE UserID = 2;

INSERT INTO FoodDictionary (FoodName, FoodCategory, CaloriesPer100g) VALUES
('米饭', '主食', 116.00),
('鸡胸肉', '肉蛋水产', 165.00),
('苹果', '水果', 52.00),
('鸡蛋', '肉蛋水产', 143.00),
('面条', '主食', 138.00),
('馒头', '主食', 223.00),
('全麦面包', '主食', 247.00),
('燕麦粥', '主食', 68.00),
('红薯', '主食', 86.00),
('土豆', '主食', 77.00),
('牛肉', '肉蛋水产', 250.00),
('瘦猪肉', '肉蛋水产', 143.00),
('三文鱼', '肉蛋水产', 208.00),
('虾仁', '肉蛋水产', 99.00),
('豆腐', '豆制品', 76.00),
('豆浆', '饮品', 33.00),
('牛奶', '奶制品', 61.00),
('酸奶', '奶制品', 59.00),
('香蕉', '水果', 89.00),
('橙子', '水果', 47.00),
('番茄', '蔬菜', 18.00),
('西兰花', '蔬菜', 34.00),
('黄瓜', '蔬菜', 16.00),
('生菜', '蔬菜', 15.00),
('胡萝卜', '蔬菜', 41.00),
('花生', '坚果', 567.00),
('核桃', '坚果', 654.00),
('黑咖啡', '饮品', 2.00),
('可乐', '饮品', 42.00),
('奶茶', '饮品', 70.00),
('炸鸡', '快餐', 260.00),
('薯条', '快餐', 312.00),
('披萨', '快餐', 266.00),
('汉堡', '快餐', 295.00),
('油条', '早餐', 386.00),
('包子', '早餐', 230.00),
('饺子', '早餐', 240.00),
('馄饨', '早餐', 170.00),
('白粥', '主食', 46.00),
('小米粥', '主食', 46.00),
('皮蛋瘦肉粥', '主食', 65.00),
('豆腐脑', '早餐', 47.00),
('鸡蛋羹', '早餐', 62.00),
('煎饼果子', '早餐', 280.00),
('鸡蛋灌饼', '早餐', 260.00),
('豆沙包', '早餐', 240.00),
('蛋炒饭', '主食', 190.00),
('炒面', '主食', 210.00),
('凉皮', '主食', 117.00),
('米粉', '主食', 150.00),
('河粉', '主食', 160.00),
('牛肉面', '主食', 120.00),
('兰州拉面', '主食', 110.00),
('麻辣烫', '家常菜', 90.00),
('红烧肉', '家常菜', 470.00),
('宫保鸡丁', '家常菜', 180.00),
('鱼香肉丝', '家常菜', 190.00),
('青椒肉丝', '家常菜', 150.00),
('西红柿炒鸡蛋', '家常菜', 110.00),
('麻婆豆腐', '家常菜', 130.00),
('酸辣土豆丝', '家常菜', 120.00),
('清炒时蔬', '家常菜', 45.00),
('炒青菜', '家常菜', 60.00),
('紫菜蛋花汤', '汤类', 30.00),
('烤鸭', '肉蛋水产', 240.00),
('烤鸡腿', '肉蛋水产', 215.00),
('鸡翅', '肉蛋水产', 194.00),
('猪排', '肉蛋水产', 250.00),
('火腿肠', '肉蛋水产', 212.00),
('粽子', '主食', 195.00),
('汤圆', '甜品', 250.00),
('月饼', '甜品', 420.00),
('西瓜', '水果', 31.00),
('葡萄', '水果', 69.00),
('草莓', '水果', 32.00),
('蓝莓', '水果', 57.00),
('梨', '水果', 57.00),
('桃子', '水果', 42.00),
('猕猴桃', '水果', 61.00),
('芒果', '水果', 60.00),
('菠萝', '水果', 50.00),
('哈密瓜', '水果', 34.00),
('菠菜', '蔬菜', 23.00),
('花菜', '蔬菜', 25.00),
('茄子', '蔬菜', 25.00),
('蘑菇', '蔬菜', 22.00),
('玉米', '主食', 112.00),
('毛豆', '豆制品', 131.00),
('海带', '蔬菜', 13.00),
('薯片', '零食', 536.00),
('巧克力', '零食', 546.00),
('饼干', '零食', 433.00),
('冰淇淋', '甜品', 207.00),
('蛋糕', '甜品', 347.00),
('绿茶', '饮品', 1.00),
('橙汁', '饮品', 45.00),
('酸梅汤', '饮品', 42.00),
('啤酒', '饮品', 43.00);

-- 为常见系统内置食物补充三大营养素估算值（单位：每 100 克）。
UPDATE FoodDictionary SET ProteinPer100g = 2.60, CarbsPer100g = 25.90, FatPer100g = 0.30 WHERE FoodName = '米饭' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 31.00, CarbsPer100g = 0.00, FatPer100g = 3.60 WHERE FoodName = '鸡胸肉' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 0.30, CarbsPer100g = 13.80, FatPer100g = 0.20 WHERE FoodName = '苹果' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 12.60, CarbsPer100g = 1.10, FatPer100g = 9.50 WHERE FoodName = '鸡蛋' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 4.50, CarbsPer100g = 25.00, FatPer100g = 1.00 WHERE FoodName = '面条' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 7.00, CarbsPer100g = 47.00, FatPer100g = 1.10 WHERE FoodName = '馒头' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 12.00, CarbsPer100g = 41.00, FatPer100g = 4.20 WHERE FoodName = '全麦面包' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 2.40, CarbsPer100g = 12.00, FatPer100g = 1.40 WHERE FoodName = '燕麦粥' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 1.60, CarbsPer100g = 20.10, FatPer100g = 0.10 WHERE FoodName = '红薯' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 2.00, CarbsPer100g = 17.00, FatPer100g = 0.10 WHERE FoodName = '土豆' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 26.00, CarbsPer100g = 0.00, FatPer100g = 15.00 WHERE FoodName = '牛肉' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 20.30, CarbsPer100g = 1.50, FatPer100g = 6.20 WHERE FoodName = '瘦猪肉' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 20.00, CarbsPer100g = 0.00, FatPer100g = 13.00 WHERE FoodName = '三文鱼' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 24.00, CarbsPer100g = 0.20, FatPer100g = 0.30 WHERE FoodName = '虾仁' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 8.10, CarbsPer100g = 1.90, FatPer100g = 4.80 WHERE FoodName = '豆腐' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 3.20, CarbsPer100g = 4.80, FatPer100g = 3.30 WHERE FoodName = '牛奶' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 1.10, CarbsPer100g = 22.80, FatPer100g = 0.30 WHERE FoodName = '香蕉' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 2.80, CarbsPer100g = 6.60, FatPer100g = 0.40 WHERE FoodName = '西兰花' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 6.50, CarbsPer100g = 28.00, FatPer100g = 7.00 WHERE FoodName = '蛋炒饭' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 6.00, CarbsPer100g = 5.00, FatPer100g = 7.00 WHERE FoodName = '西红柿炒鸡蛋' AND IsSystem = 1;
UPDATE FoodDictionary SET ProteinPer100g = 7.00, CarbsPer100g = 6.00, FatPer100g = 8.00 WHERE FoodName = '麻婆豆腐' AND IsSystem = 1;

INSERT INTO ExerciseDictionary (ExerciseName, CaloriesPerMinute) VALUES
('跑步', 10.00),
('骑行', 8.00),
('游泳', 9.50),
('快走', 5.00),
('力量训练', 6.50),
('瑜伽', 3.00),
('跳绳', 12.00);

-- 合法的饮食记录插入示例，BEFORE INSERT 触发器会自动计算 TotalFoodCalories。
INSERT INTO DietLog (UserID, FoodID, WeightGrams, LogDate)
VALUES
(1, 1, 200.00, '2026-05-26'),
(1, 2, 150.00, '2026-05-26'),
(2, 3, 180.00, '2026-05-26');

INSERT INTO ExerciseLog (UserID, ExerciseID, DurationMinutes, LogDate)
VALUES
(1, 1, 28.00, '2026-05-26'),
(2, 4, 35.00, '2026-05-26');

INSERT INTO DailySummary (UserID, LogDate, TotalIntakeCalories, TotalExerciseCalories)
SELECT UserID, LogDate, SUM(TotalFoodCalories)
       AS TotalIntakeCalories,
       0 AS TotalExerciseCalories
  FROM DietLog
 GROUP BY UserID, LogDate;

INSERT INTO DailySummary (UserID, LogDate, TotalIntakeCalories, TotalExerciseCalories)
SELECT UserID, LogDate, 0, SUM(TotalExerciseCalories)
  FROM ExerciseLog
 GROUP BY UserID, LogDate
ON DUPLICATE KEY UPDATE
  TotalExerciseCalories = VALUES(TotalExerciseCalories);
