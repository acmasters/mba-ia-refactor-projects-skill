const { PAYMENT_STATUS } = require('../models/paymentModel');

const UNKNOWN_STUDENT = 'Unknown';

class ReportController {
    constructor({ reports }) {
        this._reports = reports;
    }

    async financialReport() {
        const rows = await this._reports.financialRows();
        const courses = new Map();

        for (const row of rows) {
            if (!courses.has(row.course_id)) {
                courses.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
            }
            if (row.enrollment_id === null) continue;

            const entry = courses.get(row.course_id);
            if (row.payment_status === PAYMENT_STATUS.PAID) {
                entry.revenue += row.payment_amount;
            }
            entry.students.push({
                student: row.user_name ?? UNKNOWN_STUDENT,
                paid: row.payment_amount ?? 0,
            });
        }

        return { status: 200, body: [...courses.values()] };
    }
}

module.exports = { ReportController };
