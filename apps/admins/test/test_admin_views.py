# import pytest
# from django.urls import reverse
# from rest_framework.test import APIClient
# from rest_framework import status
# from apps.authentication.models import Role, Customuser
# from apps.admins.models import AdminPersonalInfo


# @pytest.fixture
# def api_client():
#     return APIClient()


# @pytest.fixture
# @pytest.mark.django_db
# def admin_user():
#     """Create an admin user with role=admin."""
#     role = Role.objects.create(role="admin")
#     user = Customuser.objects.create(
#         email="admin@gmail.com",
#         password="testpass123",
#         first_name="Admin",
#         last_name="User",
#         role=role,
#     )
#     return user


# @pytest.fixture
# @pytest.mark.django_db
# def admin_profile(admin_user):
#     """Create Admin profile linked to admin user."""
#     return AdminPersonalInfo.objects.create(
#         custom_user_id=admin_user,
#         full_name="Admin User",
#         email="admin@gmail.com",
#         mobile="1234567890",
#     )


# @pytest.mark.django_db
# def test_retrieve_admin_profile(api_client, admin_user, admin_profile):
#     api_client.force_authenticate(user=admin_user)
#     url = reverse("personal-info-detail", args=[admin_profile.admin_id])

#     response = api_client.get(url)

#     assert response.status_code == status.HTTP_200_OK
#     assert response.data["data"]["email"] == admin_profile.email
#     assert response.data["data"]["full_name"] == admin_profile.full_name


# @pytest.mark.django_db
# def test_retrieve_profile_not_found(api_client, admin_user):
#     api_client.force_authenticate(user=admin_user)
#     url = reverse("personal-info-detail", args=["non-existent-id"])
#     print(url,"indehd non existent")
#     response = api_client.get(url)

#     assert response.status_code == status.HTTP_404_NOT_FOUND
#     assert response.data["status"] == "error"


# @pytest.mark.django_db
# def test_update_admin_profile(api_client, admin_user, admin_profile):
#     api_client.force_authenticate(user=admin_user)
#     url = reverse("personal-info-detail", args=[admin_profile.admin_id])


#     data = {"full_name": "Updated Admin"}
#     response = api_client.patch(url, data)

#     assert response.status_code == status.HTTP_200_OK
#     assert response.data["status"] == "success"
#     assert response.data["data"]["full_name"] == "Updated Admin"


# @pytest.mark.django_db
# def test_update_with_empty_body(api_client, admin_user, admin_profile):
#     api_client.force_authenticate(user=admin_user)
#     url = reverse("personal-info-detail", args=[admin_profile.admin_id])

#     response = api_client.patch(url, {})  # empty body

#     assert response.status_code == status.HTTP_400_BAD_REQUEST
#     assert response.data["status"] == "error"


# @pytest.mark.django_db
# def test_update_profile_not_found(api_client, admin_user):
#     api_client.force_authenticate(user=admin_user)
#     url = reverse("personal-info-detail", args=["non-existent-id"])

#     data = {"full_name": "New Name"}
#     response = api_client.patch(url, data)

#     # Since service returns {"status": "error"} and not raising 404 directly
#     assert response.status_code == status.HTTP_200_OK
#     assert response.data["status"] == "error"


# @pytest.mark.django_db
# def test_delete_admin_profile(api_client, admin_user, admin_profile):
#     api_client.force_authenticate(user=admin_user)
#     url = reverse("personal-info-detail", args=[admin_profile.admin_id])

#     response = api_client.delete(url)

#     assert response.status_code == status.HTTP_204_NO_CONTENT
#     assert AdminPersonalInfo.objects.filter(admin_id=admin_profile.admin_id).count() == 0


# @pytest.mark.django_db
# def test_delete_profile_not_found(api_client, admin_user):
#     api_client.force_authenticate(user=admin_user)
#     url = reverse("personal-info-detail", args=["non-existent-id"])

#     response = api_client.delete(url)

#     assert response.status_code == status.HTTP_404_NOT_FOUND
#     assert response.data["status"] == "error"


# @pytest.mark.django_db
# def test_retrieve_requires_authentication(api_client, admin_profile):
#     url = reverse("personal-info-detail", args=[admin_profile.admin_id])

#     response = api_client.get(url)

#     assert response.status_code == status.HTTP_401_UNAUTHORIZED


# @pytest.mark.django_db
# def test_update_requires_admin_role(api_client, admin_profile):
#     """If user has no admin role, should fail IsAdminUser check."""
#     # Create normal user without admin role
#     user = Customuser.objects.create(
#         email="user@gmail.com",
#         password="testpass123",
#         first_name="Normal",
#         last_name="User",
#         role=Role.objects.create(role="customer"),
#     )
#     api_client.force_authenticate(user=user)
#     url = reverse("personal-info-detail", args=[admin_profile.admin_id])

#     response = api_client.patch(url, {"full_name": "Hacker"})

#     assert response.status_code == status.HTTP_403_FORBIDDEN
