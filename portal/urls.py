from django.urls import path
from . import accounts, views, editorial, articles, personal_listening, inbox_views
from .teacher import teacher
from . import vocabulary_views as vocab

urlpatterns = [
    path(f'{purpose}/', accounts.account, {'purpose':purpose}, name=purpose)
    for purpose in ('login','register','reset')
] + [
    path('logout/',accounts.sign_out,name='logout'),
    path('',views.home,name='home'),
    path('ales/', vocab.home, name='ales'),
    path('ales/words/', vocab.words, name='ales_words'),
    path('ales/start/', vocab.start, name='ales_start'),
    path('ales/<uuid:pk>/', vocab.session, name='ales_session'),
    path('progress/',views.progress,name='progress'),
    path('progress/<uuid:pk>/practice/',views.move_to_practice,name='move_to_practice'),
    path('listening/',personal_listening.listen,name='my_listening'),
    path('listening/inbox/refresh/', inbox_views.refresh, name='inbox_refresh'),
    path('listening/inbox/<int:pk>/', inbox_views.exercise, name='inbox_exercise'),
    path('listening/<slug:track>/',personal_listening.listen,name='listening_block'),
    path('articles/', articles.library, name='articles'),
    path('articles/<uuid:pk>/', articles.read, name='article'),
    path('contribute/', articles.submit, name='contribute'),
    path('teacher/',teacher,name='teacher'),
    path('reports/<int:pk>/<int:index>/',editorial.report,name='report_problem'),
    path('events/<int:pk>/',editorial.event,name='event'),
    path('editorial/',editorial.queue,name='editorial'),
    path('editorial/<int:pk>/',editorial.queue,name='issue'),
    path('start/<slug:mode>/',views.setup,name='setup'),
    path('practice/<uuid:pk>/',views.practice,name='practice'),
    path('assets/<str:name>',views.asset,name='asset'),
]
