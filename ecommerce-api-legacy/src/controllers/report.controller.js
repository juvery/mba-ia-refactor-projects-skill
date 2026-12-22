const { PAYMENT_STATUS } = require('../models/paymentStatus');

const UNKNOWN_STUDENT = 'Unknown';

class ReportController {
  constructor({ enrollments }) { this.enrollments = enrollments; }

  async financialReport() {
    const courses = new Map();

    for (const row of await this.enrollments.listByCourse()) {
      if (!courses.has(row.course_id)) {
        courses.set(row.course_id, { course: row.title, revenue: 0, students: [] });
      }
      if (row.enrollment_id === null) continue;

      const entry = courses.get(row.course_id);
      if (row.status === PAYMENT_STATUS.PAID) entry.revenue += row.amount;
      entry.students.push({ student: row.student_name ?? UNKNOWN_STUDENT, paid: row.amount ?? 0 });
    }

    return [...courses.values()];
  }
}

module.exports = ReportController;
