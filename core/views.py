from django.shortcuts import redirect, render

def root_redirect(request):
    return redirect('home')

def home(request):
    return render(request, 'core/home.html')

def privacy_policy(request):
    return render(request, 'core/legal/privacy.html')

def terms_of_service(request):
    return render(request, 'core/legal/terms.html')

def cookie_policy(request):
    return render(request, 'core/legal/cookies.html')

def acceptable_use_policy(request):
    return render(request, 'core/legal/acceptable_use.html')
