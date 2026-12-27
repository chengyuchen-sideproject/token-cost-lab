// Deliberately vulnerable AI-generated Express snippet for testing vibe_sec_audit.py
const express = require('express');
const cors = require('cors');
const { exec } = require('child_process');

const app = express();
const JWT_SECRET = process.env.JWT_SECRET || "super-secret-dev-fallback";
const OPENAI_KEY = "sk-proj-1234567890abcdefghijklmnop";

app.use(cors({ origin: '*', credentials: true }));

app.post('/webhooks/stripe', (req, res) => {
  const event = req.body;
  res.json({ received: true, type: event.type });
});

app.get('/api/admin/users', async (req, res) => {
  const query = `SELECT * FROM users WHERE org = '${req.query.org}'`;
  exec(`echo ${req.query.org}`);
  res.json({ query });
});
