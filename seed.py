"""DB 를 비우고 시드 데이터를 다시 넣는다.

사용: python seed.py
(서버를 처음 실행할 때는 DB 가 비어 있으면 자동으로 시드되므로 따로 실행하지 않아도 된다.)
"""
import db


def main():
    db_path = db.DEFAULT_DB_PATH
    if db_path.exists():
        db_path.unlink()
    conn = db.connect(db_path)
    db.init_db(conn)
    count = db.seed(conn)
    conn.close()
    print(f"{db_path.name} 를 새로 만들고 게시글 {count}개를 넣었습니다.")


if __name__ == "__main__":
    main()
