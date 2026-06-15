import json
import os
from datetime import date
from urllib import error as url_error
from urllib import request as url_request

from pymysql import MySQLError
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_connection


SYSTEM_FOOD_MACROS = {
    "米饭": (2.60, 25.90, 0.30),
    "鸡胸肉": (31.00, 0.00, 3.60),
    "苹果": (0.30, 13.80, 0.20),
    "鸡蛋": (12.60, 1.10, 9.50),
    "面条": (4.50, 25.00, 1.00),
    "馒头": (7.00, 47.00, 1.10),
    "全麦面包": (12.00, 41.00, 4.20),
    "燕麦粥": (2.40, 12.00, 1.40),
    "红薯": (1.60, 20.10, 0.10),
    "土豆": (2.00, 17.00, 0.10),
    "牛肉": (26.00, 0.00, 15.00),
    "瘦猪肉": (20.30, 1.50, 6.20),
    "三文鱼": (20.00, 0.00, 13.00),
    "虾仁": (24.00, 0.20, 0.30),
    "豆腐": (8.10, 1.90, 4.80),
    "豆浆": (3.00, 3.60, 1.60),
    "牛奶": (3.20, 4.80, 3.30),
    "酸奶": (3.50, 7.00, 1.80),
    "香蕉": (1.10, 22.80, 0.30),
    "橙子": (0.90, 11.80, 0.10),
    "番茄": (0.90, 3.90, 0.20),
    "西兰花": (2.80, 6.60, 0.40),
    "黄瓜": (0.70, 3.60, 0.10),
    "生菜": (1.40, 2.90, 0.20),
    "胡萝卜": (0.90, 9.60, 0.20),
    "花生": (25.80, 16.10, 49.20),
    "核桃": (15.20, 13.70, 65.20),
    "可乐": (0.00, 10.60, 0.00),
    "奶茶": (1.20, 11.00, 2.60),
    "炸鸡": (18.00, 12.00, 17.00),
    "薯条": (3.40, 41.00, 15.00),
    "披萨": (11.00, 33.00, 10.00),
    "汉堡": (12.00, 30.00, 14.00),
    "油条": (6.90, 51.00, 17.60),
    "包子": (7.00, 34.00, 7.00),
    "饺子": (8.00, 26.00, 12.00),
    "馄饨": (7.00, 22.00, 6.00),
    "白粥": (1.10, 9.80, 0.20),
    "小米粥": (1.40, 8.40, 0.70),
    "皮蛋瘦肉粥": (3.00, 8.50, 2.00),
    "豆腐脑": (3.50, 4.00, 2.00),
    "鸡蛋羹": (5.50, 1.50, 4.00),
    "煎饼果子": (9.00, 35.00, 12.00),
    "鸡蛋灌饼": (9.00, 32.00, 11.00),
    "豆沙包": (6.00, 45.00, 4.00),
    "蛋炒饭": (6.50, 28.00, 7.00),
    "炒面": (6.00, 32.00, 8.00),
    "凉皮": (4.00, 23.00, 2.00),
    "米粉": (3.00, 31.00, 1.20),
    "河粉": (3.00, 33.00, 1.50),
    "牛肉面": (6.50, 18.00, 3.00),
    "兰州拉面": (6.00, 17.00, 2.50),
    "麻辣烫": (5.00, 8.00, 5.00),
    "红烧肉": (10.00, 6.00, 45.00),
    "宫保鸡丁": (13.00, 10.00, 10.00),
    "鱼香肉丝": (12.00, 12.00, 11.00),
    "青椒肉丝": (11.00, 7.00, 8.00),
    "西红柿炒鸡蛋": (6.00, 5.00, 7.00),
    "麻婆豆腐": (7.00, 6.00, 8.00),
    "酸辣土豆丝": (2.00, 17.00, 6.00),
    "清炒时蔬": (2.00, 5.00, 2.00),
    "炒青菜": (2.00, 5.00, 3.00),
    "紫菜蛋花汤": (2.50, 1.50, 1.50),
    "烤鸭": (19.00, 1.00, 18.00),
    "烤鸡腿": (24.00, 0.00, 11.00),
    "鸡翅": (19.00, 0.00, 12.00),
    "猪排": (20.00, 6.00, 15.00),
    "火腿肠": (12.00, 8.00, 16.00),
    "粽子": (5.00, 38.00, 5.00),
    "汤圆": (4.00, 45.00, 7.00),
    "月饼": (7.00, 55.00, 18.00),
    "西瓜": (0.60, 7.60, 0.20),
    "葡萄": (0.70, 18.00, 0.20),
    "草莓": (0.70, 7.70, 0.30),
    "蓝莓": (0.70, 14.50, 0.30),
    "梨": (0.40, 15.20, 0.10),
    "桃子": (0.90, 10.00, 0.30),
    "猕猴桃": (1.10, 14.70, 0.50),
    "芒果": (0.80, 15.00, 0.40),
    "菠萝": (0.50, 13.10, 0.10),
    "哈密瓜": (0.80, 8.20, 0.20),
    "菠菜": (2.90, 3.60, 0.40),
    "花菜": (1.90, 5.00, 0.30),
    "茄子": (1.00, 5.90, 0.20),
    "蘑菇": (3.10, 3.30, 0.30),
    "玉米": (3.40, 25.00, 1.50),
    "毛豆": (13.10, 10.50, 5.00),
    "海带": (1.20, 2.10, 0.10),
    "薯片": (6.50, 53.00, 35.00),
    "巧克力": (4.90, 61.00, 31.00),
    "饼干": (7.00, 70.00, 14.00),
    "冰淇淋": (3.50, 24.00, 11.00),
    "蛋糕": (6.00, 50.00, 15.00),
    "橙汁": (0.70, 10.40, 0.20),
    "酸梅汤": (0.10, 10.50, 0.00),
    "啤酒": (0.50, 3.60, 0.00),
}


def get_current_user_id():
    return int(os.getenv("CURRENT_USER_ID", "1"))


def _nullable_decimal(value):
    if value is None or value == "":
        return None
    return value


def ensure_product_schema():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            alter_statements = [
                "ALTER TABLE Users ADD Gender VARCHAR(10) NOT NULL DEFAULT '男'",
                "ALTER TABLE Users ADD PasswordHash VARCHAR(255) NULL",
                "ALTER TABLE Users ADD Age INT NOT NULL DEFAULT 25",
                "ALTER TABLE Users ADD HeightCm DECIMAL(6,2) NOT NULL DEFAULT 170.00",
                "ALTER TABLE Users ADD WeightKg DECIMAL(6,2) NOT NULL DEFAULT 65.00",
                "ALTER TABLE Users ADD ActivityFactor DECIMAL(4,2) NOT NULL DEFAULT 1.40",
                "ALTER TABLE Users ADD TargetIntakeCalories DECIMAL(10,2) NOT NULL DEFAULT 1800.00",
                "ALTER TABLE Users ADD TargetExerciseCalories DECIMAL(10,2) NOT NULL DEFAULT 300.00",
                "ALTER TABLE DailySummary ADD TotalExerciseCalories DECIMAL(10,2) NOT NULL DEFAULT 0",
                "ALTER TABLE FoodDictionary ADD IsSystem TINYINT NOT NULL DEFAULT 1",
                "ALTER TABLE FoodDictionary ADD OwnerUserID INT NULL",
                "ALTER TABLE FoodDictionary ADD ProteinPer100g DECIMAL(10,2) NULL",
                "ALTER TABLE FoodDictionary ADD CarbsPer100g DECIMAL(10,2) NULL",
                "ALTER TABLE FoodDictionary ADD FatPer100g DECIMAL(10,2) NULL",
                "ALTER TABLE ExerciseDictionary ADD IsSystem TINYINT NOT NULL DEFAULT 1",
                "ALTER TABLE ExerciseDictionary ADD OwnerUserID INT NULL",
                "ALTER TABLE AiPlanTask ADD TaskType VARCHAR(20) NOT NULL DEFAULT 'manual'",
                "ALTER TABLE AiPlanTask ADD TargetMacro VARCHAR(20) NULL",
                "ALTER TABLE AiPlanTask ADD TargetValue DECIMAL(10,2) NULL",
                "ALTER TABLE AiPlanTask ADD Unit VARCHAR(20) NULL",
                "ALTER TABLE AiPlanTask ADD AutoCompletedAt DATETIME NULL",
            ]
            for statement in alter_statements:
                try:
                    cursor.execute(statement)
                except MySQLError as exc:
                    if exc.args[0] not in (1060, 1146):
                        raise

            for statement in (
                "ALTER TABLE FoodDictionary DROP INDEX FoodName",
                "ALTER TABLE ExerciseDictionary DROP INDEX ExerciseName",
            ):
                try:
                    cursor.execute(statement)
                except MySQLError as exc:
                    if exc.args[0] != 1091:
                        raise

            try:
                cursor.execute(
                    """
                    CREATE TABLE ExerciseLog (
                      ExerciseLogID INT AUTO_INCREMENT PRIMARY KEY,
                      UserID INT NOT NULL,
                      ExerciseID INT NOT NULL,
                      DurationMinutes DECIMAL(10,2) NOT NULL,
                      TotalExerciseCalories DECIMAL(10,2) NOT NULL DEFAULT 0,
                      LogDate DATE NOT NULL,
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
                    ) ENGINE=InnoDB
                    """
                )
            except MySQLError as exc:
                if exc.args[0] != 1050:
                    raise

            for statement in (
                """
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
                ) ENGINE=InnoDB
                """,
                """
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
                ) ENGINE=InnoDB
                """,
            ):
                try:
                    cursor.execute(statement)
                except MySQLError as exc:
                    if exc.args[0] != 1050:
                        raise

            try:
                cursor.execute(
                    """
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
                    END
                    """
                )
            except MySQLError as exc:
                if exc.args[0] not in (1235, 1359):
                    raise

            system_exercises = [
                ("快走", 5.00),
                ("力量训练", 6.50),
                ("瑜伽", 3.00),
                ("跳绳", 12.00),
            ]
            for name, calories in system_exercises:
                cursor.execute(
                    """
                    SELECT ExerciseID
                      FROM ExerciseDictionary
                     WHERE ExerciseName = %s
                       AND IsSystem = 1
                     LIMIT 1
                    """,
                    (name,),
                )
                if cursor.fetchone() is None:
                    cursor.execute(
                        """
                        INSERT INTO ExerciseDictionary
                          (ExerciseName, CaloriesPerMinute, IsSystem, OwnerUserID)
                        VALUES (%s, %s, 1, NULL)
                        """,
                        (name, calories),
                    )
            cursor.execute(
                """
                DELETE FROM ExerciseDictionary
                 WHERE IsSystem = 1
                   AND ExerciseName IN
                       ('高位下拉', '坐姿划船', '卧推', '深蹲', '硬拉',
                        '肩推', '二头弯举', '三头下压', '卷腹', '椭圆机')
                """
            )
            for food_name, macros in SYSTEM_FOOD_MACROS.items():
                cursor.execute(
                    """
                    UPDATE FoodDictionary
                       SET ProteinPer100g = %s,
                           CarbsPer100g = %s,
                           FatPer100g = %s
                     WHERE FoodName = %s
                       AND IsSystem = 1
                    """,
                    (*macros, food_name),
                )
            cursor.execute(
                """
                UPDATE Users
                   SET Gender = '男',
                       Age = 24,
                       HeightCm = 175.00,
                       WeightKg = 70.00,
                       ActivityFactor = 1.45,
                       TargetIntakeCalories = 1850.00,
                       TargetExerciseCalories = 320.00
                 WHERE UserID = 1
                   AND Age = 25
                """
            )
            cursor.execute(
                """
                UPDATE Users
                   SET PasswordHash = %s
                 WHERE PasswordHash IS NULL
                    OR PasswordHash = ''
                """,
                (generate_password_hash("123456"),),
            )
        conn.commit()
        return {"ok": True}
    except MySQLError as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def insert_diet_log_with_trigger_handling(user_id, food_id, weight_grams, log_date):
    """
    操作 2：
    插入 DietLog。MySQL BEFORE INSERT 触发器负责校验 WeightGrams，
    并计算 TotalFoodCalories。MySQL 8 触发器通过 SIGNAL 抛出明确错误，
    Python 负责捕获异常并返回给前端。
    """
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            cursor.execute(
                """
                INSERT INTO DietLog (UserID, FoodID, WeightGrams, LogDate)
                VALUES (%s, %s, %s, %s)
                """,
                (user_id, food_id, weight_grams, log_date),
            )
            log_id = cursor.lastrowid

            cursor.execute(
                """
                SELECT LogID, UserID, FoodID, WeightGrams, TotalFoodCalories, LogDate
                  FROM DietLog
                 WHERE LogID = %s
                """,
                (log_id,),
            )
            new_log = cursor.fetchone()

            cursor.execute(
                """
                INSERT INTO DailySummary (UserID, LogDate, TotalIntakeCalories)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                  TotalIntakeCalories = TotalIntakeCalories + VALUES(TotalIntakeCalories)
                """,
                (new_log["UserID"], new_log["LogDate"], new_log["TotalFoodCalories"]),
            )
        conn.commit()
        return {"ok": True, "data": new_log}
    except MySQLError as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def delete_diet_log_with_transaction(log_id, user_id=None):
    """
    操作 1：
    在显式事务中删除一条 DietLog 记录，并从 DailySummary 中扣除对应热量。
    DietLog 与 DailySummary 通过 UserID + LogDate 关联。
    """
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            sql = """
                SELECT
                  d.LogID,
                  d.UserID,
                  d.LogDate,
                  d.TotalFoodCalories,
                  s.SummaryID
                FROM DietLog AS d
                INNER JOIN DailySummary AS s
                  ON d.UserID = s.UserID
                 AND d.LogDate = s.LogDate
                WHERE d.LogID = %s
            """
            params = [log_id]
            if user_id is not None:
                sql += " AND d.UserID = %s"
                params.append(user_id)
            sql += """
                FOR UPDATE
            """
            cursor.execute(sql, params)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("未找到对应的饮食记录或每日汇总记录。")

            cursor.execute(
                """
                UPDATE DailySummary
                   SET TotalIntakeCalories = GREATEST(TotalIntakeCalories - %s, 0)
                 WHERE SummaryID = %s
                """,
                (row["TotalFoodCalories"], row["SummaryID"]),
            )
            cursor.execute("DELETE FROM DietLog WHERE LogID = %s", (log_id,))
        conn.commit()
        return {"ok": True, "deleted": row}
    except Exception as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def update_diet_log_weight_success(log_id, new_weight_grams, user_id=None):
    """
    操作 3 正常场景：
    调用存储过程 UpdateDietLogWeight(LogID, NewWeightGrams)。
    该过程关联 DietLog + FoodDictionary，并同步 DailySummary。
    """
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            if user_id is not None:
                cursor.execute(
                    """
                    SELECT LogID
                      FROM DietLog
                     WHERE LogID = %s
                       AND UserID = %s
                    """,
                    (log_id, user_id),
                )
                if cursor.fetchone() is None:
                    return {"ok": False, "error": "只能修改自己的饮食记录"}
            cursor.callproc("UpdateDietLogWeight", (log_id, new_weight_grams))
            cursor.execute(
                """
                SELECT LogID, UserID, FoodID, WeightGrams, TotalFoodCalories, LogDate
                  FROM DietLog
                 WHERE LogID = %s
                """,
                (log_id,),
            )
            updated_log = cursor.fetchone()
        conn.commit()
        return {"ok": True, "data": updated_log}
    except MySQLError as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def update_diet_log_weight_failure(log_id):
    """
    操作 3 报错场景：
    传入非法重量。MySQL 8 存储过程通过 SIGNAL 中断并回滚。
    """
    return update_diet_log_weight_success(log_id, -10)


def query_user_daily_diet_view(user_id, log_date=None):
    """
    操作 4：
    查询 UserDailyDietView，该视图关联 Users、DietLog 和 FoodDictionary。
    """
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            params = [user_id]
            sql = """
                SELECT v.LogID, v.Username, v.LogDate, v.FoodCategory, v.FoodName,
                       v.WeightGrams, v.TotalFoodCalories,
                       CASE
                         WHEN f.ProteinPer100g IS NULL THEN NULL
                         ELSE ROUND(v.WeightGrams * f.ProteinPer100g / 100, 2)
                       END AS ProteinGrams,
                       CASE
                         WHEN f.CarbsPer100g IS NULL THEN NULL
                         ELSE ROUND(v.WeightGrams * f.CarbsPer100g / 100, 2)
                       END AS CarbsGrams,
                       CASE
                         WHEN f.FatPer100g IS NULL THEN NULL
                         ELSE ROUND(v.WeightGrams * f.FatPer100g / 100, 2)
                       END AS FatGrams,
                       CASE
                         WHEN f.ProteinPer100g IS NULL
                           OR f.CarbsPer100g IS NULL
                           OR f.FatPer100g IS NULL
                         THEN 0 ELSE 1
                       END AS HasMacroData
                  FROM UserDailyDietView AS v
                  INNER JOIN DietLog AS d ON v.LogID = d.LogID
                  INNER JOIN FoodDictionary AS f ON d.FoodID = f.FoodID
                 WHERE v.UserID = %s
            """
            if log_date:
                sql += " AND v.LogDate = %s"
                params.append(log_date)
            sql += " ORDER BY v.LogDate DESC, v.FoodCategory ASC, v.FoodName ASC"
            cursor.execute(sql, params)
            return {"ok": True, "data": cursor.fetchall()}
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def list_users():
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT UserID, Username FROM Users ORDER BY UserID")
            return {"ok": True, "data": cursor.fetchall()}
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        if conn:
            conn.close()


def list_foods(user_id=None):
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT FoodID, FoodName, FoodCategory, CaloriesPer100g,
                       ProteinPer100g, CarbsPer100g, FatPer100g,
                       IsSystem, OwnerUserID
                  FROM FoodDictionary
                 WHERE IsSystem = 1 OR OwnerUserID = %s
                 ORDER BY IsSystem DESC, FoodCategory, FoodID
                """
                ,
                (user_id or 0,),
            )
            return {"ok": True, "data": cursor.fetchall()}
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        if conn:
            conn.close()


def query_daily_summary(user_id):
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT SummaryID, UserID, LogDate, TotalIntakeCalories, TotalExerciseCalories
                  FROM DailySummary
                 WHERE UserID = %s
                 ORDER BY LogDate DESC
                """,
                (user_id,),
            )
            summaries = cursor.fetchall()
            cursor.execute(
                """
                SELECT d.LogDate,
                       ROUND(SUM(CASE WHEN f.ProteinPer100g IS NULL THEN 0 ELSE d.WeightGrams * f.ProteinPer100g / 100 END), 2)
                         AS TotalProteinGrams,
                       ROUND(SUM(CASE WHEN f.CarbsPer100g IS NULL THEN 0 ELSE d.WeightGrams * f.CarbsPer100g / 100 END), 2)
                         AS TotalCarbsGrams,
                       ROUND(SUM(CASE WHEN f.FatPer100g IS NULL THEN 0 ELSE d.WeightGrams * f.FatPer100g / 100 END), 2)
                         AS TotalFatGrams,
                       SUM(CASE
                         WHEN f.ProteinPer100g IS NULL
                           OR f.CarbsPer100g IS NULL
                           OR f.FatPer100g IS NULL
                         THEN 1 ELSE 0
                       END) AS MissingMacroFoodCount
                  FROM DietLog AS d
                  INNER JOIN FoodDictionary AS f ON d.FoodID = f.FoodID
                 WHERE d.UserID = %s
                 GROUP BY d.LogDate
                """,
                (user_id,),
            )
            macros_by_date = {row["LogDate"]: row for row in cursor.fetchall()}
            for summary in summaries:
                macros = macros_by_date.get(summary["LogDate"], {})
                summary["TotalProteinGrams"] = macros.get("TotalProteinGrams") or 0
                summary["TotalCarbsGrams"] = macros.get("TotalCarbsGrams") or 0
                summary["TotalFatGrams"] = macros.get("TotalFatGrams") or 0
                summary["MissingMacroFoodCount"] = int(macros.get("MissingMacroFoodCount") or 0)
            return {"ok": True, "data": summaries}
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        if conn:
            conn.close()


def get_user_profile(user_id):
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT UserID, Username, Gender, Age, HeightCm, WeightKg,
                       ActivityFactor, TargetIntakeCalories, TargetExerciseCalories
                  FROM Users
                 WHERE UserID = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return {"ok": False, "error": "当前用户不存在"}
            return {"ok": True, "data": row}
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        if conn:
            conn.close()


def update_user_profile(user_id, payload):
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE Users
                   SET Gender = %s,
                       Age = %s,
                       HeightCm = %s,
                       WeightKg = %s,
                       ActivityFactor = %s,
                       TargetIntakeCalories = %s,
                       TargetExerciseCalories = %s
                 WHERE UserID = %s
                """,
                (
                    payload["Gender"],
                    payload["Age"],
                    payload["HeightCm"],
                    payload["WeightKg"],
                    payload["ActivityFactor"],
                    payload["TargetIntakeCalories"],
                    payload["TargetExerciseCalories"],
                    user_id,
                ),
            )
        conn.commit()
        return get_user_profile(user_id)
    except (KeyError, MySQLError) as exc:
        if conn:
            conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        if conn:
            conn.close()


def list_exercises(user_id=None):
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT ExerciseID, ExerciseName, CaloriesPerMinute, IsSystem, OwnerUserID
                  FROM ExerciseDictionary
                 WHERE IsSystem = 1 OR OwnerUserID = %s
                 ORDER BY IsSystem DESC, ExerciseID
                """
                ,
                (user_id or 0,),
            )
            return {"ok": True, "data": cursor.fetchall()}
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        if conn:
            conn.close()


def find_or_create_user(username):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT UserID FROM Users WHERE Username = %s", (username,))
            row = cursor.fetchone()
            if row is None:
                cursor.execute("INSERT INTO Users (Username) VALUES (%s)", (username,))
                user_id = cursor.lastrowid
            else:
                user_id = row["UserID"]
        conn.commit()
        return get_user_profile(user_id)
    except MySQLError as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def register_user(username, password):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT UserID FROM Users WHERE Username = %s", (username,))
            if cursor.fetchone() is not None:
                return {"ok": False, "error": "用户名已存在"}
            cursor.execute(
                """
                INSERT INTO Users (Username, PasswordHash)
                VALUES (%s, %s)
                """,
                (username, generate_password_hash(password)),
            )
            user_id = cursor.lastrowid
        conn.commit()
        return get_user_profile(user_id)
    except MySQLError as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def authenticate_user(username, password):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT UserID, PasswordHash
                  FROM Users
                 WHERE Username = %s
                """,
                (username,),
            )
            row = cursor.fetchone()
            if row is None or not row["PasswordHash"]:
                return {"ok": False, "error": "用户名或密码错误"}
            if not check_password_hash(row["PasswordHash"], password):
                return {"ok": False, "error": "用户名或密码错误"}
            return get_user_profile(row["UserID"])
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def create_custom_food(user_id, payload):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO FoodDictionary
                  (FoodName, FoodCategory, CaloriesPer100g,
                   ProteinPer100g, CarbsPer100g, FatPer100g,
                   IsSystem, OwnerUserID)
                VALUES (%s, %s, %s, %s, %s, %s, 0, %s)
                """,
                (
                    payload["FoodName"],
                    payload.get("FoodCategory", "个人食物"),
                    payload["CaloriesPer100g"],
                    _nullable_decimal(payload.get("ProteinPer100g")),
                    _nullable_decimal(payload.get("CarbsPer100g")),
                    _nullable_decimal(payload.get("FatPer100g")),
                    user_id,
                ),
            )
        conn.commit()
        return {"ok": True}
    except (KeyError, MySQLError) as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def update_custom_food(user_id, food_id, payload):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE FoodDictionary
                   SET FoodName = %s,
                       FoodCategory = %s,
                       CaloriesPer100g = %s,
                       ProteinPer100g = %s,
                       CarbsPer100g = %s,
                       FatPer100g = %s
                 WHERE FoodID = %s
                   AND OwnerUserID = %s
                   AND IsSystem = 0
                """,
                (
                    payload["FoodName"],
                    payload.get("FoodCategory", "个人食物"),
                    payload["CaloriesPer100g"],
                    _nullable_decimal(payload.get("ProteinPer100g")),
                    _nullable_decimal(payload.get("CarbsPer100g")),
                    _nullable_decimal(payload.get("FatPer100g")),
                    food_id,
                    user_id,
                ),
            )
            if cursor.rowcount == 0:
                return {"ok": False, "error": "只能编辑自己添加的食物"}
        conn.commit()
        return {"ok": True}
    except (KeyError, MySQLError) as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def delete_custom_food(user_id, food_id):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM FoodDictionary
                 WHERE FoodID = %s
                   AND OwnerUserID = %s
                   AND IsSystem = 0
                """,
                (food_id, user_id),
            )
            if cursor.rowcount == 0:
                return {"ok": False, "error": "只能删除自己添加的个人食物"}
        conn.commit()
        return {"ok": True}
    except MySQLError as exc:
        conn.rollback()
        if exc.args and exc.args[0] == 1451:
            return {"ok": False, "error": "该食物已有历史饮食记录引用，不能删除，可改名或调整热量"}
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def create_custom_exercise(user_id, payload):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO ExerciseDictionary
                  (ExerciseName, CaloriesPerMinute, IsSystem, OwnerUserID)
                VALUES (%s, %s, 0, %s)
                """,
                (payload["ExerciseName"], payload["CaloriesPerMinute"], user_id),
            )
        conn.commit()
        return {"ok": True}
    except (KeyError, MySQLError) as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def update_custom_exercise(user_id, exercise_id, payload):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE ExerciseDictionary
                   SET ExerciseName = %s,
                       CaloriesPerMinute = %s
                 WHERE ExerciseID = %s
                   AND OwnerUserID = %s
                   AND IsSystem = 0
                """,
                (payload["ExerciseName"], payload["CaloriesPerMinute"], exercise_id, user_id),
            )
            if cursor.rowcount == 0:
                return {"ok": False, "error": "只能编辑自己添加的运动"}
        conn.commit()
        return {"ok": True}
    except (KeyError, MySQLError) as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def delete_custom_exercise(user_id, exercise_id):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM ExerciseDictionary
                 WHERE ExerciseID = %s
                   AND OwnerUserID = %s
                   AND IsSystem = 0
                """,
                (exercise_id, user_id),
            )
            if cursor.rowcount == 0:
                return {"ok": False, "error": "只能删除自己添加的个人运动"}
        conn.commit()
        return {"ok": True}
    except MySQLError as exc:
        conn.rollback()
        if exc.args and exc.args[0] == 1451:
            return {"ok": False, "error": "该运动已有历史记录引用，不能删除，可改名或调整热量"}
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def insert_exercise_log(user_id, exercise_id, duration_minutes, log_date):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            cursor.execute(
                """
                INSERT INTO ExerciseLog (UserID, ExerciseID, DurationMinutes, LogDate)
                VALUES (%s, %s, %s, %s)
                """,
                (user_id, exercise_id, duration_minutes, log_date),
            )
            exercise_log_id = cursor.lastrowid
            cursor.execute(
                """
                SELECT ExerciseLogID, UserID, ExerciseID, DurationMinutes,
                       TotalExerciseCalories, LogDate
                  FROM ExerciseLog
                 WHERE ExerciseLogID = %s
                """,
                (exercise_log_id,),
            )
            new_log = cursor.fetchone()
            cursor.execute(
                """
                INSERT INTO DailySummary (UserID, LogDate, TotalIntakeCalories, TotalExerciseCalories)
                VALUES (%s, %s, 0, %s)
                ON DUPLICATE KEY UPDATE
                  TotalExerciseCalories = TotalExerciseCalories + VALUES(TotalExerciseCalories)
                """,
                (new_log["UserID"], new_log["LogDate"], new_log["TotalExerciseCalories"]),
            )
        conn.commit()
        return {"ok": True, "data": new_log}
    except MySQLError as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def query_exercise_logs(user_id, log_date=None):
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            params = [user_id]
            sql = """
                SELECT e.ExerciseLogID, e.LogDate, d.ExerciseName,
                       e.DurationMinutes, e.TotalExerciseCalories
                  FROM ExerciseLog AS e
                  INNER JOIN ExerciseDictionary AS d ON e.ExerciseID = d.ExerciseID
                 WHERE e.UserID = %s
            """
            if log_date:
                sql += " AND e.LogDate = %s"
                params.append(log_date)
            sql += " ORDER BY e.LogDate DESC, e.ExerciseLogID DESC"
            cursor.execute(sql, params)
            return {"ok": True, "data": cursor.fetchall()}
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        if conn:
            conn.close()


def _extract_json_object(text):
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("AI 返回内容不是有效 JSON")
    return json.loads(text[start : end + 1])


def _normalize_ai_tasks(tasks):
    normalized = []
    if not isinstance(tasks, list):
        tasks = []
    for item in tasks[:7]:
        if isinstance(item, str):
            title = item.strip()
            detail = ""
            task_type = "manual"
            target_macro = None
            target_value = None
            unit = None
        elif isinstance(item, dict):
            title = str(item.get("title") or item.get("TaskTitle") or "").strip()
            detail = str(item.get("detail") or item.get("TaskDetail") or "").strip()
            target_macro = item.get("target_macro") or item.get("TargetMacro")
            target_value = item.get("target_value") or item.get("TargetValue")
            unit = item.get("unit") or item.get("Unit") or ("g" if target_macro else None)
            task_type = item.get("task_type") or item.get("TaskType") or ("macro" if target_macro else "manual")
        else:
            continue
        target_macro = str(target_macro or "").strip().lower() or None
        if target_macro not in ("protein", "carbs", "fat"):
            target_macro = None
        try:
            target_value = float(target_value) if target_value is not None and str(target_value).strip() != "" else None
        except (TypeError, ValueError):
            target_value = None
        if not target_macro or not target_value or target_value <= 0:
            task_type = "manual"
            target_macro = None
            target_value = None
            unit = None
        else:
            task_type = "macro"
        if title:
            normalized.append({
                "title": title[:160],
                "detail": detail[:500],
                "task_type": task_type,
                "target_macro": target_macro,
                "target_value": target_value,
                "unit": str(unit or "g")[:20] if unit else None,
            })
    if not normalized:
        normalized = [
            {"title": "记录今日三餐和碳水来源", "detail": "先建立饮食基线，再决定是否采用碳循环或碳水渐降。", "task_type": "manual", "target_macro": None, "target_value": None, "unit": None},
            {"title": "根据训练日调整主食", "detail": "训练日前后优先安排米饭、面、土豆等主食。", "task_type": "manual", "target_macro": None, "target_value": None, "unit": None},
            {"title": "复盘一周体重和精神状态", "detail": "不要只看一天波动，结合训练表现和饥饿感调整。", "task_type": "manual", "target_macro": None, "target_value": None, "unit": None},
        ]
    return normalized[:7]


def _call_openai_compatible_ai(question, profile):
    api_key = (os.getenv("AI_API_KEY") or os.getenv("RELAY_API_KEY") or "").strip()
    if not api_key:
        return {"ok": False, "error": "请先在 backend/.env 中配置 AI_API_KEY 或 RELAY_API_KEY"}

    api_base = (os.getenv("AI_API_BASE") or os.getenv("RELAY_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("AI_MODEL") or os.getenv("RELAY_MODEL") or "gpt-4o-mini"
    profile_text = (
        f"用户资料：性别 {profile.get('Gender')}，年龄 {profile.get('Age')}，"
        f"身高 {profile.get('HeightCm')}cm，体重 {profile.get('WeightKg')}kg，"
        f"目标摄入 {profile.get('TargetIntakeCalories')}kcal，"
        f"目标运动 {profile.get('TargetExerciseCalories')}kcal。"
    )
    system_prompt = (
        "你是一个面向中文用户的饮食与运动计划助手。"
        "请给出温和、可执行、非医疗诊断的建议。"
        "如果用户涉及疾病、孕期、进食障碍、极端节食或明显健康风险，必须建议咨询医生或营养师。"
        "必须只返回一个 JSON 对象，字段为 reply、plan_title、tasks。"
        "tasks 是 3 到 7 个任务对象数组，每个任务包含 title、detail、task_type、target_macro、target_value、unit。"
        "其中至少 3 个任务必须是宏量营养目标：task_type 为 macro，target_macro 分别使用 protein、carbs、fat，target_value 为今日目标克数，unit 为 g。"
        "普通行动建议任务 task_type 为 manual，target_macro、target_value、unit 可以为空。"
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"{profile_text}\n用户问题：{question}"},
        ],
        "temperature": 0.65,
        "max_tokens": 1200,
    }
    req = url_request.Request(
        f"{api_base}/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with url_request.urlopen(req, timeout=45) as response:
            raw = response.read().decode("utf-8")
    except url_error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        return {"ok": False, "error": f"AI 接口请求失败：{exc.code} {detail[:200]}"}
    except (url_error.URLError, TimeoutError) as exc:
        return {"ok": False, "error": f"AI 接口连接失败：{exc}"}

    try:
        api_result = json.loads(raw)
        content = api_result["choices"][0]["message"]["content"]
        parsed = _extract_json_object(content)
    except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
        return {"ok": False, "error": f"AI 返回格式解析失败：{exc}"}

    reply = str(parsed.get("reply") or "").strip()
    title = str(parsed.get("plan_title") or "AI 饮食计划").strip()
    tasks = _normalize_ai_tasks(parsed.get("tasks"))
    if not reply:
        return {"ok": False, "error": "AI 返回内容为空"}
    return {"ok": True, "data": {"reply": reply, "plan_title": title[:120], "tasks": tasks}}


def create_ai_advice_plan(user_id, question):
    question = (question or "").strip()
    if not question:
        return {"ok": False, "error": "请输入想咨询的问题"}
    if len(question) > 500:
        return {"ok": False, "error": "问题请控制在 500 字以内"}

    profile_result = get_user_profile(user_id)
    if not profile_result.get("ok"):
        return profile_result
    ai_result = _call_openai_compatible_ai(question, profile_result["data"])
    if not ai_result.get("ok"):
        return ai_result

    data = ai_result["data"]
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO AiAdvicePlan
                  (UserID, UserQuestion, AiReply, PlanTitle)
                VALUES (%s, %s, %s, %s)
                """,
                (user_id, question, data["reply"], data["plan_title"]),
            )
            plan_id = cursor.lastrowid
            for index, task in enumerate(data["tasks"], start=1):
                cursor.execute(
                    """
                    INSERT INTO AiPlanTask
                      (PlanID, UserID, TaskTitle, TaskDetail, TaskType,
                       TargetMacro, TargetValue, Unit, SortOrder)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        plan_id,
                        user_id,
                        task["title"],
                        task["detail"],
                        task["task_type"],
                        task["target_macro"],
                        task["target_value"],
                        task["unit"],
                        index,
                    ),
                )
        conn.commit()
        return get_ai_plan(user_id, plan_id)
    except MySQLError as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def get_ai_plan(user_id, plan_id):
    result = list_ai_plans(user_id, plan_id=plan_id)
    if not result.get("ok"):
        return result
    if not result["data"]:
        return {"ok": False, "error": "未找到对应的 AI 计划"}
    return {"ok": True, "data": result["data"][0]}


def _query_today_macro_totals(cursor, user_id):
    cursor.execute(
        """
        SELECT ROUND(SUM(CASE WHEN f.ProteinPer100g IS NULL THEN 0 ELSE d.WeightGrams * f.ProteinPer100g / 100 END), 2)
                 AS protein,
               ROUND(SUM(CASE WHEN f.CarbsPer100g IS NULL THEN 0 ELSE d.WeightGrams * f.CarbsPer100g / 100 END), 2)
                 AS carbs,
               ROUND(SUM(CASE WHEN f.FatPer100g IS NULL THEN 0 ELSE d.WeightGrams * f.FatPer100g / 100 END), 2)
                 AS fat,
               SUM(CASE
                 WHEN f.ProteinPer100g IS NULL
                   OR f.CarbsPer100g IS NULL
                   OR f.FatPer100g IS NULL
                 THEN 1 ELSE 0
               END) AS missing_count
          FROM DietLog AS d
          INNER JOIN FoodDictionary AS f ON d.FoodID = f.FoodID
         WHERE d.UserID = %s
           AND d.LogDate = %s
        """,
        (user_id, date.today().isoformat()),
    )
    row = cursor.fetchone() or {}
    return {
        "protein": float(row.get("protein") or 0),
        "carbs": float(row.get("carbs") or 0),
        "fat": float(row.get("fat") or 0),
        "missing_count": int(row.get("missing_count") or 0),
    }


def list_ai_plans(user_id, plan_id=None):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            today_macros = _query_today_macro_totals(cursor, user_id)
            params = [user_id]
            sql = """
                SELECT PlanID, UserID, UserQuestion, AiReply, PlanTitle,
                       DATE_FORMAT(CreatedAt, '%%Y-%%m-%%d %%H:%%i:%%s') AS CreatedAt
                  FROM AiAdvicePlan
                 WHERE UserID = %s
            """
            if plan_id is not None:
                sql += " AND PlanID = %s"
                params.append(plan_id)
            sql += " ORDER BY CreatedAt DESC, PlanID DESC LIMIT 20"
            cursor.execute(sql, params)
            plans = cursor.fetchall()
            if not plans:
                return {"ok": True, "data": []}

            plan_ids = [plan["PlanID"] for plan in plans]
            placeholders = ",".join(["%s"] * len(plan_ids))
            cursor.execute(
                f"""
                SELECT TaskID, PlanID, UserID, TaskTitle, TaskDetail, SortOrder,
                       TaskType, TargetMacro, TargetValue, Unit, IsCompleted,
                       DATE_FORMAT(CompletedAt, '%%Y-%%m-%%d %%H:%%i:%%s') AS CompletedAt,
                       DATE_FORMAT(AutoCompletedAt, '%%Y-%%m-%%d %%H:%%i:%%s') AS AutoCompletedAt
                  FROM AiPlanTask
                 WHERE UserID = %s
                   AND PlanID IN ({placeholders})
                 ORDER BY SortOrder ASC, TaskID ASC
                """,
                [user_id, *plan_ids],
            )
            tasks_by_plan = {plan_id: [] for plan_id in plan_ids}
            for task in cursor.fetchall():
                task["IsCompleted"] = bool(task["IsCompleted"])
                target_macro = task.get("TargetMacro")
                target_value = float(task.get("TargetValue") or 0)
                current_value = today_macros.get(target_macro or "", 0)
                task["CurrentValue"] = round(current_value, 2)
                task["IsAutoCompletedToday"] = bool(
                    task.get("TaskType") == "macro"
                    and target_macro in ("protein", "carbs", "fat")
                    and target_value > 0
                    and current_value >= target_value
                )
                tasks_by_plan.setdefault(task["PlanID"], []).append(task)
            for plan in plans:
                plan["Tasks"] = tasks_by_plan.get(plan["PlanID"], [])
                plan["TodayMacros"] = {
                    "TotalProteinGrams": today_macros["protein"],
                    "TotalCarbsGrams": today_macros["carbs"],
                    "TotalFatGrams": today_macros["fat"],
                    "MissingMacroFoodCount": today_macros["missing_count"],
                }
            return {"ok": True, "data": plans}
    except MySQLError as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def toggle_ai_plan_task(user_id, task_id):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            cursor.execute(
                """
                SELECT TaskID, IsCompleted
                  FROM AiPlanTask
                 WHERE TaskID = %s
                   AND UserID = %s
                 FOR UPDATE
                """,
                (task_id, user_id),
            )
            row = cursor.fetchone()
            if row is None:
                conn.rollback()
                return {"ok": False, "error": "未找到对应的计划任务"}
            next_completed = 0 if row["IsCompleted"] else 1
            cursor.execute(
                """
                UPDATE AiPlanTask
                   SET IsCompleted = %s,
                       CompletedAt = CASE WHEN %s = 1 THEN NOW() ELSE NULL END
                 WHERE TaskID = %s
                   AND UserID = %s
                """,
                (next_completed, next_completed, task_id, user_id),
            )
            cursor.execute(
                """
                SELECT TaskID, PlanID, UserID, TaskTitle, TaskDetail, SortOrder,
                       TaskType, TargetMacro, TargetValue, Unit, IsCompleted,
                       DATE_FORMAT(CompletedAt, '%%Y-%%m-%%d %%H:%%i:%%s') AS CompletedAt,
                       DATE_FORMAT(AutoCompletedAt, '%%Y-%%m-%%d %%H:%%i:%%s') AS AutoCompletedAt
                  FROM AiPlanTask
                 WHERE TaskID = %s
                   AND UserID = %s
                """,
                (task_id, user_id),
            )
            updated = cursor.fetchone()
        conn.commit()
        updated["IsCompleted"] = bool(updated["IsCompleted"])
        return {"ok": True, "data": updated}
    except MySQLError as exc:
        conn.rollback()
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


if __name__ == "__main__":
    print("触发器插入成功场景:", insert_diet_log_with_trigger_handling(1, 3, 120, "2026-05-26"))
    print("触发器插入失败场景:", insert_diet_log_with_trigger_handling(1, 3, 6000, "2026-05-26"))
    print("存储过程更新成功场景:", update_diet_log_weight_success(2, 220))
    print("存储过程更新失败场景:", update_diet_log_weight_failure(2))
    print("视图查询:", query_user_daily_diet_view(1, "2026-05-26"))
