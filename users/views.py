from django.shortcuts import render, redirect
from django.contrib.auth import login
from .forms import StudentSignupForm

def signup(request):
    """
    Handles student registration and automatic login.
    """
    if request.method == 'POST':
        form = StudentSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = StudentSignupForm()
    return render(request, 'users/signup.html', {'form': form})
