# Supabase + Vercel setup (free tiers)

Rafik stores everything in Supabase Postgres and uses Supabase pg_cron to make the scheduled calls.
Never paste these values into chat, code or Git: only into Vercel's environment variables.

## 1. Create the database
1. supabase.com > New project (free). Region: the closest to Tunisia (e.g. Frankfurt). Save the database password.
2. Project > **Connect** > **Transaction pooler**. Copy the URI (port **6543**) and put your database password in it.

## 2. Add the variables in Vercel
Vercel > project > Settings > Environment Variables (Production), then **Redeploy**:

| Name | Value |
|---|---|
| `DATABASE_URL` | the pooler URI from step 1 |
| `RAFIK_SECRET` | any long random string |
| `RAFIK_CRON_SECRET` | another long random string |
| `RAFIK_SEED_PATIENT_EMAIL` | the patient account's email |
| `RAFIK_SEED_DOCTOR_EMAIL` | the doctor account's email |
| `RAFIK_SEED_PASSWORD` | the first password for both accounts (8+ characters) |

The tables are created on the first request. The two seeded accounts are created once, linked, with two weeks of
history. The demo (Amira, Karim, the demo doctor, code `DEMO26`) is kept separate and never touches real accounts.

## 3. Turn on the scheduled calls
Supabase > Database > Extensions: enable **pg_cron** and **pg_net**. Then SQL Editor, replace the two values, run:

```sql
select cron.schedule('rafik-tick', '* * * * *', $$
  select net.http_post(
    url := 'https://YOUR-APP.vercel.app/api/cron/tick',
    headers := '{"Content-Type": "application/json", "X-Cron-Secret": "YOUR_RAFIK_CRON_SECRET"}'::jsonb
  );
$$);
```

Every minute Rafik checks whose medicine time or check-in is due and rings their app (incoming-call screen).
Check it: `select * from cron.job_run_details order by start_time desc limit 5;`
Note: free Supabase projects pause after 7 days without activity; open the dashboard the day before a demo.

## 4. GitHub
Nothing to add: the existing workflow deploys `main` to Vercel, and the tests use SQLite.
