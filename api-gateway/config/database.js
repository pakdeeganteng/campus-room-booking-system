
const { Pool } = require('pg');
require('dotenv').config();

const pool = new Pool({
    host: process.env.AUTH_DB_HOST,
    port: process.env.AUTH_DB_PORT,
    database: process.env.AUTH_DB_NAME,
    user: process.env.AUTH_DB_USER,
    password: process.env.AUTH_DB_PASSWORD,
});

pool.on('error', (error) => {
    console.error('Unexpected PostgreSQL error:', error.message);
});

module.exports = pool;
