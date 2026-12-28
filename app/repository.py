from datetime import date

# table and column names come only from application code, never from user input
OLD_WALLPAPERS = {f"pexels-{n}.jpg": f"{i}.jpg" for i, n in enumerate((
    "agnieszka-taggart-3157904-41390339", "apasaric-4344759", "duc-nguyen-2149183346-41378379",
    "felix-mittermeier-1269789", "felix-mittermeier-2832064", "lara-373848-1824597"), 1)}

class Repo:
    def __init__(self, db):
        self.db = db

    def get(self, key, default=None):
        row = self.one("SELECT value FROM user_settings WHERE key=?", key)
        return row[0] if row else default

    def put(self, key, value):
        with self.db.transaction() as c:
            c.execute("INSERT OR REPLACE INTO user_settings VALUES(?,?)", (key, value))

    def rows(self, sql, *args):
        return self.db.conn.execute(sql, args).fetchall()

    def one(self, sql, *args):
        return self.db.conn.execute(sql, args).fetchone()

    def _insert(self, c, table, data):
        sql = f"INSERT INTO {table}({','.join(data)}) VALUES({','.join('?' * len(data))})"
        return c.execute(sql, list(data.values())).lastrowid

    def _update(self, c, table, id_, data):
        c.execute(f"UPDATE {table} SET {','.join(k + '=?' for k in data)} WHERE id=?", [*data.values(), id_])

    def save(self, table, data, id_=None):
        with self.db.transaction() as c:
            if id_ is None:
                return self._insert(c, table, data)
            self._update(c, table, id_, data)
            return id_

    def delete(self, table, id_):
        with self.db.transaction() as c:
            c.execute(f"DELETE FROM {table} WHERE id=?", (id_,))

    def save_study(self, data, lesson_ids, id_=None):
        with self.db.transaction() as c:
            for lid in lesson_ids:
                if not c.execute("SELECT 1 FROM lessons WHERE id=? AND subject_id=?", (lid, data["subject_id"])).fetchone():
                    raise ValueError("That lesson belongs to another subject.")
            if id_ is None:
                id_ = self._insert(c, "study_sessions", data)
            else:
                self._update(c, "study_sessions", id_, data)
                c.execute("DELETE FROM study_session_lessons WHERE session_id=?", (id_,))
            for lid in set(lesson_ids):
                c.execute("INSERT INTO study_session_lessons VALUES(?,?)", (id_, lid))
        return id_

    def save_gym(self, data, exercises, id_=None):
        with self.db.transaction() as c:
            if id_ is None:
                id_ = self._insert(c, "gym_sessions", data)
            else:
                self._update(c, "gym_sessions", id_, data)
                c.execute("DELETE FROM gym_session_exercises WHERE session_id=?", (id_,))
            for e in exercises:
                self._insert(c, "gym_session_exercises", {**e, "session_id": id_})
        return id_

    def subject_stats(self, sid):
        return self.one("""SELECT
          (SELECT COALESCE(SUM(minutes),0) FROM study_sessions WHERE subject_id=:s) minutes,
          (SELECT COUNT(*) FROM study_sessions WHERE subject_id=:s) sessions,
          COUNT(*) lessons, COALESCE(SUM(status='covered'),0) covered,
          SUM(CASE WHEN status='covered' THEN marks END) marks
          FROM lessons WHERE subject_id=:s""".replace(":s", str(int(sid))))

    def lessons(self, sid):
        return self.rows("""SELECT l.*, MAX(s.date) last, COUNT(s.id) sessions, COALESCE(SUM(s.minutes),0) minutes
          FROM lessons l LEFT JOIN study_session_lessons x ON x.lesson_id=l.id
          LEFT JOIN study_sessions s ON s.id=x.session_id
          WHERE l.subject_id=? GROUP BY l.id ORDER BY l.created_at DESC, l.id DESC""", sid)

    def sessions(self, sid, lesson_id=None):
        return self.rows("""SELECT * FROM study_sessions WHERE subject_id=? AND (? IS NULL OR id IN
          (SELECT session_id FROM study_session_lessons WHERE lesson_id=?))
          ORDER BY date DESC, start_time DESC, id DESC""", sid, lesson_id, lesson_id)

def dot_colour(last, today=None):
    if not last:
        return "#7F8EA8"
    days = ((today or date.today()) - date.fromisoformat(last)).days
    return "#3DDC97" if days <= 28 else "#FFC857" if days <= 76 else "#FF5D6C"

def hm(minutes):
    return f"{minutes // 60}h {minutes % 60:02d}m"
