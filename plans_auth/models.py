import uuid


class RemoteUser:
    """
    Non-persistent user object built from a validated JWT payload.
    Implements the interface DRF permissions check against.
    Never stored in the DB — this service owns no user records.
    """
    is_authenticated = True
    is_anonymous = False

    def __init__(self, payload: dict):
        self.id = payload.get('sub', str(uuid.uuid4()))
        self.email = payload.get('email', '')
        self.role = payload.get('role', 'client')  # 'trainer' or 'client'
        self.name = payload.get('name', '')

    @property
    def is_trainer(self):
        return self.role == 'trainer'

    @property
    def pk(self):
        return self.id

    def __str__(self):
        return f'{self.email} ({self.role})'
