from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import Task, Project, Employee, Department   # ← обязательно импортировать Department

@login_required
def task_board(request):
    projects = Project.objects.filter(is_active=True)
    statuses = Task.STATUS_CHOICES

    # Проверяем, является ли пользователь ведущим разработчиком
    is_lead = False
    current_employee_id = None
    try:
        employee = request.user.employee
        current_employee_id = employee.id
        if employee.position == 'Ведущий разработчик':
            is_lead = True
    except Employee.DoesNotExist:
        pass

    return render(request, 'tasks/board.html', {
        'projects': projects,
        'statuses': statuses,
        'is_lead': is_lead,
        'current_employee_id': current_employee_id,
    })

@login_required
def dashboard(request):
    departments = Department.objects.all()
    is_lead = False
    current_employee = None
    headed_departments = []
    try:
        current_employee = request.user.employee
        if current_employee.position == 'Ведущий разработчик':
            is_lead = True
        # Начальник отдела (может возглавлять несколько)
        headed_departments = Department.objects.filter(head=current_employee)
    except Employee.DoesNotExist:
        pass

    context = {
        'departments': departments,
        'is_lead': is_lead,
        'headed_departments': headed_departments,
        'current_employee': current_employee,
    }
    return render(request, 'tasks/dashboard.html', context)