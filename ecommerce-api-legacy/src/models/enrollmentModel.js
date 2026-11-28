class EnrollmentModel {
    constructor(db) {
        this._db = db;
    }

    async create({ userId, courseId }, executor = this._db) {
        const { lastID } = await executor.run(
            'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
            [userId, courseId],
        );
        return lastID;
    }
}

module.exports = { EnrollmentModel };
