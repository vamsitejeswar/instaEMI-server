from rest_framework import permissions

class IsCustomer(permissions.BasePermission):
    """
    Permission to allow only admin users to access admin endpoints.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Access the role field correctly as per your Role model
        user_role = getattr(request.user.role, "role", None)  
        print(f"User role in permissions: {user_role}")

        return user_role and user_role.lower() == "customer"