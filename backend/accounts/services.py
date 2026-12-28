from .models import AuditLog, Notification


def create_notification(user, title, message, link=""):

    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        link=link
    )



def record_audit(
        actor,
        action,
        entity_type,
        entity_id=None,
        old_values=None,
        new_values=None
):

    return AuditLog.objects.create(
        user=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_values=old_values,
        new_values=new_values
    )