from app.services.tasks.resume_tasks import test_task


result = test_task.delay("Hello from FastAPI project!")

print("Task ID:", result.id)
print("Task State:", result.state)

task_result = result.get(timeout=10)

print("Result:", task_result)