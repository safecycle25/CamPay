from celery import Celery

# Create a standalone Celery instance
celery = Celery(__name__,
                broker='redis://localhost:6379/0',
                backend='redis://localhost:6379/1')

celery.conf.update(
    task_serializer='json',
    result_serializer='json',
    accept_content=['json'],
    result_expires=3600,
    broker_pool_limit=10
)
