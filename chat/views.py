from django.shortcuts import render

def inbox_view(request):
    return render(request, 'chat/inbox.html')
