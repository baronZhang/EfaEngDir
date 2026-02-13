import os
import psycopg2
from psycopg2.extras import execute_values


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "111.229.142.51"),
        port=os.getenv("DB_PORT", "5432"),
        database=os.getenv("DB_NAME", "efa_dev_db"),
        user=os.getenv("DB_USER", "myuser"),
        password=os.getenv("DB_PASSWORD", "12345678zWD.."),
    )


def update_key_vocabulary(apply=False):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            query = """
            SELECT 
                lv.lesson_id, 
                string_agg(gv.word, ', ' ORDER BY lv.sort_order) as key_vocab
            FROM lesson_vocabulary lv
            JOIN gse_vocabulary gv ON lv.gse_vocabulary_id = gv.id
            JOIN lessons l ON lv.lesson_id = l.id
            WHERE l.lesson_type = 'learning' AND lv.is_new = true
            GROUP BY lv.lesson_id
            """
            cur.execute(query)
            results = cur.fetchall()

            if not apply:
                print(f"DRY RUN: Found {len(results)} lessons to update. Sample:")
                for lesson_id, key_vocab in results[:5]:
                    print(f"Lesson {lesson_id}: {key_vocab}")
                return

            update_query = """
            UPDATE lesson_summaries ls
            SET key_vocabulary = data.key_vocab,
                updated_at = now()
            FROM (VALUES %s) AS data(lesson_id, key_vocab)
            WHERE ls.lesson_id = data.lesson_id
              AND ls.lesson_type = 'learning'
            """
            execute_values(cur, update_query, results)
            conn.commit()
            print(f"Applied update to {len(results)} rows.")
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    update_key_vocabulary(apply=args.apply)
