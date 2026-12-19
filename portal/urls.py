from django.urls import path
from . import accounts, views
from .teacher import teacher

urlpatterns = [
    path(f'{purpose}/', accounts.account, {'purpose':purpose}, name=purpose)
    for purpose in ('login','register','reset')
] + [
    path('logout/',accounts.sign_out,name='logout'),
    path('',views.home,name='home'),
    path('progress/',views.progress,name='progress'),
    path('teacher/',teacher,name='teacher'),
    path('start/<slug:mode>/',views.setup,name='setup'),
    path('practice/<uuid:pk>/',views.practice,name='practice'),
    path('assets/<str:name>',views.asset,name='asset'),
]
