import io
from rest_framework import viewsets, permissions, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from tasks.models import Task, Project, Employee, Department, TaskComment, TaskHistory
from .serializers import (
    TaskSerializer, ProjectSerializer,
    EmployeeSerializer, DepartmentSerializer,
    TaskCommentSerializer, TaskHistorySerializer
)
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill


class IsLeadDeveloper(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        try:
            return request.user.employee.position == 'Ведущий разработчик'
        except Employee.DoesNotExist:
            return False


class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.select_related(
        'project', 'created_by__user', 'assigned_to__user'
    ).all().order_by('-created_at')
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter
    ]
    # ↓ Добавлен фильтр по отделу исполнителя
    filterset_fields = ['status', 'priority', 'project', 'assigned_to', 'assigned_to__department']
    # ↑
    search_fields = ['title', 'description']
    ordering_fields = ['deadline', 'priority', 'created_at']

    def perform_create(self, serializer):
        employee = Employee.objects.get(user=self.request.user)
        serializer.save(created_by=employee)

    def perform_update(self, serializer):
        old_instance = self.get_object()
        updated_instance = serializer.save()
        changed_fields = ['status', 'priority', 'assigned_to', 'deadline',
                          'estimated_hours', 'actual_hours', 'title', 'description']
        for field in changed_fields:
            old_val = getattr(old_instance, field)
            new_val = getattr(updated_instance, field)
            if old_val != new_val:
                TaskHistory.objects.create(
                    task=updated_instance,
                    changed_by=self.request.user.employee if hasattr(self.request.user, 'employee') else None,
                    field_name=field,
                    old_value=str(old_val),
                    new_value=str(new_val)
                )

    @action(detail=True, methods=['get', 'post'], url_path='comments')
    def task_comments(self, request, pk=None):
        task = self.get_object()
        if request.method == 'GET':
            comments = task.comments.select_related('author__user').all()
            serializer = TaskCommentSerializer(comments, many=True)
            return Response(serializer.data)
        elif request.method == 'POST':
            serializer = TaskCommentSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save(author=request.user.employee, task=task)
                return Response(serializer.data, status=201)
            return Response(serializer.errors, status=400)

    @action(detail=True, methods=['get'], url_path='history')
    def task_history(self, request, pk=None):
        task = self.get_object()
        history = task.history.select_related('changed_by__user').all()
        serializer = TaskHistorySerializer(history, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='export')
    def export_tasks(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = TaskSerializer(queryset, many=True)
        tasks_data = serializer.data

        wb = Workbook()
        ws = wb.active
        ws.title = "Задачи"

        header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='0D6EFD', end_color='0D6EFD', fill_type='solid')
        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )
        header_alignment = Alignment(horizontal='center', vertical='center')
        cell_alignment = Alignment(vertical='center', wrap_text=True)

        columns = [
            'ID', 'Заголовок', 'Описание', 'Проект', 'Статус',
            'Приоритет', 'Автор', 'Исполнитель', 'Срок',
            'План. часы', 'Факт. часы', 'Создана', 'Обновлена'
        ]
        for col_num, column_title in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_num, value=column_title)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border
            cell.alignment = header_alignment

        for row_num, task in enumerate(tasks_data, 2):
            deadline = task.get('deadline')
            deadline_str = deadline[:16].replace('T', ' ') if deadline else ''
            created_at = task.get('created_at', '')
            created_at_str = created_at[:16].replace('T', ' ') if created_at else ''
            updated_at = task.get('updated_at', '')
            updated_at_str = updated_at[:16].replace('T', ' ') if updated_at else ''

            data = [
                task['id'], task['title'],
                task.get('description', '') or '',
                task.get('project_name', '') or '',
                task.get('status_display', ''),
                task.get('priority_display', ''),
                task.get('created_by_name', '') or '',
                task.get('assigned_to_name', '') or '',
                deadline_str,
                float(task['estimated_hours']),
                float(task['actual_hours']),
                created_at_str,
                updated_at_str
            ]
            for col_num, value in enumerate(data, 1):
                cell = ws.cell(row=row_num, column=col_num, value=value)
                cell.border = thin_border
                cell.alignment = cell_alignment

        for col in ws.columns:
            max_length = 0
            col_letter = col[0].column_letter
            for cell in col:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[col_letter].width = adjusted_width

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(
            buffer,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="tasks_report.xlsx"'
        return response


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticated]


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related('user', 'department').all()
    serializer_class = EmployeeSerializer
    permission_classes = [permissions.IsAuthenticated, IsLeadDeveloper]

    def destroy(self, request, *args, **kwargs):
        employee = self.get_object()
        if request.user == employee.user:
            return Response(
                {'detail': 'Вы не можете удалить свой собственный аккаунт.'},
                status=status.HTTP_403_FORBIDDEN
            )
        employee.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsLeadDeveloper]