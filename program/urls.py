from django.urls import path
from . import views

urlpatterns = [
    path('', views.SignIn, name='program'),
    path('', views.SignIn, name='signin'),
    path('signup', views.SignUp, name='signup'),
    path('signup', views.SignUp, name='program'),
    path('account', views.Dashboard, name='program'),
    path('history', views.History, name='program'),
    path('erasing', views.erasing, name='program'),
    path('recovery', views.Recovery, name='program'),
    path('Logout', views.Logout, name='program'),
    path('login/', views.LoginOperation, name='LoginOperation'),
    path('Register/', views.Register_Request, name='Register_Request'),
    path('secure-erase/', views.secure_erase_view, name='secure_erase'),
    path('recover-files/', views.recover_files_view, name='recover_files'),
    #path('download/', views.download_file_view, name='download_file'),
    path('update-profile/', views.update_profile, name='update_profile'),
    path('Logout', views.Logout, name='program'),
]