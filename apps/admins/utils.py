import logging

class DatabaseLogHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        
        
    def emit(self, record):
        try:
            from apps.admins.models.admin_models import ActivityLog
            

            ActivityLog.objects.create(
                level=record.levelname,
                message=self.format(record),
                app_name=record.name.split('.')[0],
                source=f"{record.pathname}:{record.lineno}"
            )
        except Exception as e:
            console = logging.StreamHandler()
            console.emit(record)
            print(f"Failed to log to database: {str(e)}")





    
