from app.services.tasks.resume_tasks import process_resume_task


RESUME_ID = 16


result = process_resume_task.delay(RESUME_ID)

print("Task ID:", result.id)
print("Task State:", result.state)