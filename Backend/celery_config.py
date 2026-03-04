from celery.schedules import crontab

broker_url = "redis://localhost:6379/0"
result_backend = "redis://localhost:6379/1"
timezone = "Asia/Kolkata"
broker_connection_retry_on_startup = True


# ── Celery Beat periodic task schedule ───────────────────────────
beat_schedule = {
    'daily-appointment-reminders': {
        'task': 'celery_tasks.reminders.daily_reminders',
        'schedule': crontab(hour=7, minute=30),          # Every day at 7:30 AM
    },
    'monthly-doctor-activity-report': {
        'task': 'celery_tasks.reports.monthly_report',
        'schedule': crontab(day_of_month=1, hour=8, minute=0),  # 1st of month at 8:00 AM
    },
}
