import json
import psycopg2
from psycopg2.extras import execute_values
import uuid
import os

# Database Configuration
DB_HOST = "111.229.142.51"
DB_NAME = "efa_dev_db"
DB_USER = "myuser"
DB_PASS = "12345678zWD.."
DATA_FILE = "/Users/zwdm1/EfaEngDir/EVP/data/worddata.json"


def get_connection():
    return psycopg2.connect(
        host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS
    )


def main():
    if not os.path.exists(DATA_FILE):
        print(f"Error: Data file not found at {DATA_FILE}")
        return

    print(f"Loading data from {DATA_FILE}...")
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Loaded {len(data)} entries.")

    conn = get_connection()
    cursor = conn.cursor()

    words_to_insert = []
    senses_to_insert = []

    # Statistics
    stats_levels = {}

    print("Processing data...")
    for entry in data:
        # Generate UUID for the word
        word_id = str(uuid.uuid4())

        # Prepare word record
        # Mapping: level->cefr_level, partofspeech->part_of_speech, url->source_url
        # Empty strings -> None

        def clean(val):
            if val == "":
                return None
            return val

        word_record = (
            word_id,
            entry.get("baseword"),
            clean(entry.get("guideword")),
            entry.get("level"),  # cefr_level
            clean(entry.get("partofspeech")),
            clean(entry.get("topic")),
            clean(entry.get("pronunciation")),
            clean(entry.get("word_type")),
            clean(entry.get("url")),
        )
        words_to_insert.append(word_record)

        # Update stats
        lvl = entry.get("level")
        stats_levels[lvl] = stats_levels.get(lvl, 0) + 1

        # Process senses
        senses = entry.get("senses") or []
        for sense in senses:
            sense_record = (
                str(uuid.uuid4()),  # id
                word_id,  # word_id
                clean(sense.get("definition")),
                clean(sense.get("label")),
                clean(sense.get("dict_example")),
                clean(sense.get("learner_example")),
                clean(sense.get("learner_example_cite")),
            )
            senses_to_insert.append(sense_record)

    print(f"Prepared {len(words_to_insert)} words and {len(senses_to_insert)} senses.")
    print("Inserting into database...")

    try:
        # Batch insert words
        execute_values(
            cursor,
            """
            INSERT INTO evp_words (
                id, baseword, guideword, cefr_level, part_of_speech, 
                topic, pronunciation, word_type, source_url
            ) VALUES %s
        """,
            words_to_insert,
        )

        # Batch insert senses
        if senses_to_insert:
            execute_values(
                cursor,
                """
                INSERT INTO evp_word_senses (
                    id, word_id, definition, label, dict_example, 
                    learner_example, learner_example_cite
                ) VALUES %s
            """,
                senses_to_insert,
            )

        conn.commit()
        print("Transaction committed successfully.")

        # Summary
        print("-" * 30)
        print("Import Summary:")
        print(f"Total Words Inserted: {len(words_to_insert)}")
        print(f"Total Senses Inserted: {len(senses_to_insert)}")
        print("Distribution by CEFR Level:")
        for lvl in sorted(stats_levels.keys()):
            print(f"  {lvl}: {stats_levels[lvl]}")
        print("-" * 30)

    except Exception as e:
        conn.rollback()
        print(f"Error during import: {e}")
        print("Transaction rolled back.")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
