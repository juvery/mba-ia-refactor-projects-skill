class EnrollmentModel {
  constructor(db) { this.db = db; }

  async create(userId, courseId) {
    const { lastID } = await this.db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
    return lastID;
  }

  deleteByUser(userId) {
    return this.db.run('DELETE FROM enrollments WHERE user_id = ?', [userId]);
  }

  // Uma linha por matrícula; cursos sem matrícula vêm com enrollment_id nulo.
  listByCourse() {
    return this.db.all(`
      SELECT c.id AS course_id, c.title, e.id AS enrollment_id,
             u.name AS student_name, p.amount, p.status
      FROM courses c
      LEFT JOIN enrollments e ON e.course_id = c.id
      LEFT JOIN users u ON u.id = e.user_id
      LEFT JOIN payments p ON p.enrollment_id = e.id
      ORDER BY c.id, e.id`);
  }
}

module.exports = EnrollmentModel;
