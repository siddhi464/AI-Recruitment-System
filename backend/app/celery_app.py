from celery import Celery


celery_app = Celery(
    "ai_recruitment_system",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
    include=[
        "app.services.tasks.resume_tasks",
    ],
)


celery_app.conf.update(
    # ---------------------------------------------------------
    # Serialization
    # ---------------------------------------------------------

    task_serializer="json",
    accept_content=[
        "json",
    ],
    result_serializer="json",

    # ---------------------------------------------------------
    # Timezone
    # ---------------------------------------------------------

    timezone="UTC",
    enable_utc=True,

    # ---------------------------------------------------------
    # Task routing
    # ---------------------------------------------------------

    task_routes={
        "app.services.tasks.resume_tasks.process_resume_task": {
            "queue": "ai_queue",
        },
    },

    # ---------------------------------------------------------
    # Reliability
    # ---------------------------------------------------------

    task_acks_late=True,
    task_reject_on_worker_lost=True,

    # ---------------------------------------------------------
    # Worker behavior
    # ---------------------------------------------------------

    # Only reserve one task at a time.
    # This prevents the worker from pulling a large number
    # of resume-processing tasks out of Redis in advance.
    worker_prefetch_multiplier=1,
)
