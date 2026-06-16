from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Department(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                               verbose_name="Вышестоящее подразделение")
    head = models.ForeignKey('Employee', on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='headed_department', verbose_name="Руководитель")

    class Meta:
        verbose_name = "Подразделение"
        verbose_name_plural = "Подразделения"

    def __str__(self):
        return self.name

class Employee(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True,
                                   verbose_name="Подразделение")
    position = models.CharField(max_length=100, verbose_name="Должность")
    phone = models.CharField(max_length=20, blank=True)

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"

    def __str__(self):
        return f"{self.user.last_name} {self.user.first_name} - {self.position}"

class Project(models.Model):
    name = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(verbose_name="Описание")
    start_date = models.DateField(default=timezone.now, verbose_name="Дата начала")
    end_date = models.DateField(null=True, blank=True, verbose_name="Дата окончания")
    manager = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True,
                                related_name='managed_projects', verbose_name="Руководитель")
    members = models.ManyToManyField(Employee, related_name='projects', verbose_name="Участники")
    is_active = models.BooleanField(default=True, verbose_name="Активен")

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"

    def __str__(self):
        return self.name

class Task(models.Model):
    STATUS_CHOICES = [
        ('NEW', 'Новая'),
        ('ASSIGNED', 'Назначена'),
        ('IN_PROGRESS', 'В работе'),
        ('REVIEW', 'На проверке'),
        ('COMPLETED', 'Завершена'),
        ('CANCELLED', 'Отменена'),
    ]
    PRIORITY_CHOICES = [
        ('LOW', 'Низкий'),
        ('MEDIUM', 'Средний'),
        ('HIGH', 'Высокий'),
        ('CRITICAL', 'Критический'),
    ]

    title = models.CharField(max_length=200, verbose_name="Заголовок")
    description = models.TextField(verbose_name="Описание")
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='tasks', verbose_name="Проект")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES,
                              default='NEW', verbose_name="Статус")
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES,
                                default='MEDIUM', verbose_name="Приоритет")
    created_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True,
                                   related_name='created_tasks', verbose_name="Автор")
    assigned_to = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='assigned_tasks', verbose_name="Исполнитель")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создана")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлена")
    deadline = models.DateTimeField(null=True, blank=True, verbose_name="Срок выполнения")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Завершена")
    estimated_hours = models.DecimalField(max_digits=6, decimal_places=1, default=0,
                                          verbose_name="Плановая трудоёмкость (ч)")
    actual_hours = models.DecimalField(max_digits=6, decimal_places=1, default=0,
                                       verbose_name="Фактическая трудоёмкость (ч)")

    class Meta:
        verbose_name = "Задача"
        verbose_name_plural = "Задачи"
        ordering = ['-priority', 'deadline']

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"
    
class TaskComment(models.Model):
    """Комментарии к задаче (для учёта коммуникаций)"""
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(Employee, on_delete=models.CASCADE)
    text = models.TextField(verbose_name="Комментарий")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ['-created_at']

    def __str__(self):
        return f"Комментарий от {self.author} к задаче {self.task.id}"

class TaskHistory(models.Model):
    """История изменений задачи (аудит)"""
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='history')
    changed_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True)
    field_name = models.CharField(max_length=50)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "История изменения"
        verbose_name_plural = "История изменений"