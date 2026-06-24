import os
from celery import Celery
from celery.signals import task_prerun, task_postrun, task_failure, task_success
import logging

logger = logging.getLogger('celery_tasks')

# Set default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')

# Create Celery app
app = Celery('core')

# Configure Celery from Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')


# import apps.document_processing.ocr_backend

# Auto-discover tasks from all installed apps
app.autodiscover_tasks()


@app.task(bind=True)
def debug_task(self):
    """Debug task to test Celery setup"""
    print(f'Request: {self.request!r}')
    logger.info(f'Debug task executed: {self.request!r}')
    return f'Request: {self.request!r}'


# Signal handlers for better task monitoring
@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **extra):
    """Log when task starts"""
    logger.info(f"Task {task.name} [{task_id}] started with args={args}, kwargs={kwargs}")


@task_postrun.connect
def task_postrun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, retval=None, **extra):
    """Log when task completes"""
    logger.info(f"Task {task.name} [{task_id}] completed with result={retval}")


@task_failure.connect
def task_failure_handler(sender=None, task_id=None, exception=None, args=None, kwargs=None, traceback=None, einfo=None, **extra):
    """Log when task fails"""
    logger.error(f"Task {sender.name} [{task_id}] failed with exception: {exception}")
    logger.error(f"Traceback: {traceback}")


@task_success.connect
def task_success_handler(sender=None, result=None, **kwargs):
    """Log when task succeeds"""
    logger.info(f"Task {sender.name} succeeded with result: {result}")