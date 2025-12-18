from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_page, name='login'),
    path('login/', views.login_page, name='login'),
    path('register/', views.register_page, name='register'),
    path('index/', views.index, name='index'),
    # path('edit-profile/', views.edit_profile, name='edit_profile'),
    path('logout/', views.logout_user, name='logout'),
    path('admin_login/', views.admin_login, name='admin_login'),
    # path('admin_register/', views.admin_register, name='admin_register'),
    path('admin_home/', views.admin_home, name='admin_home'),
    path('admin_logout/', views.admin_logout, name='admin_logout'),
    path('plagiarism/', views.plagiarism_checker, name='plagiarism'),
    path('translate/', views.translate_view, name='translate'),
    path('summarize/', views.summarize_view, name='summarize'),
    # path('paraphrase/', views.paraphrase_text, name='paraphrase'),
    path('feedback/', views.feedback_view, name='feedback'),
    path('admin_feedback1/', views.admin_feedback1, name='admin_feedback1'),
    path('admin_userdetails/', views.admin_userdetails, name='admin_userdetails'),
    # path('', views.paraphraser_view, name='paraphraser_home'),
    path('paraphraser/', views.paraphraser_view, name='paraphraser'),

    


    ]

