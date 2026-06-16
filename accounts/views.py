from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from tasks.models import Employee
from .forms import RegisterForm

def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            phone = form.cleaned_data.get('phone')
            Employee.objects.get_or_create(
                user=user,
                defaults={'position': 'Гость', 'phone': phone}
            )
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Добро пожаловать, {username}! Вы успешно зарегистрированы.')
                return redirect('task_board')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме.')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})

@login_required
def profile(request):
    try:
        employee = request.user.employee
    except Employee.DoesNotExist:
        employee = None
    return render(request, 'accounts/profile.html', {'employee': employee})

@login_required
def employee_list(request):
    employees = Employee.objects.select_related('user', 'department').all()
    is_lead = False
    try:
        if request.user.employee.position == 'Ведущий разработчик':
            is_lead = True
    except Employee.DoesNotExist:
        pass
    return render(request, 'accounts/employee_list.html', {
        'employees': employees,
        'is_lead': is_lead
    })
