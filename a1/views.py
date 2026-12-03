from django.contrib import messages
from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import redirect, render
from pymongo.errors import PyMongoError

from .forms import RegistrationForm
from .mongodb import get_student_collection, parse_object_id, serialize_student


def _build_student_document(form):
    student = form.cleaned_data.copy()
    student['department_display'] = dict(
        form.fields['department'].choices
    )[student['department']]
    student['semester_display'] = dict(
        form.fields['semester'].choices
    )[student['semester']]
    return student


def home(request):
    return render(request, 'index.html')


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            student = _build_student_document(form)
            try:
                get_student_collection().insert_one(student)
            except (ImproperlyConfigured, PyMongoError) as exc:
                messages.error(request, f'Could not save student to MongoDB: {exc}')
            else:
                messages.success(request, 'Registration saved successfully.')
                return redirect('register')
    else:
        form = RegistrationForm()

    return render(request, 'register.html', {'form': form, 'is_edit': False})


def student_list(request):
    query = request.GET.get('q', '').strip()
    students = []
    try:
        docs = list(get_student_collection().find())
        docs.reverse()
        students = [serialize_student(doc) for doc in docs]
        if query:
            needle = query.lower()
            students = [
                s for s in students
                if needle in s.get('name', '').lower()
                or needle in s.get('roll_number', '').lower()
                or needle in s.get('email', '').lower()
                or needle in s.get('department', '').lower()
                or needle in s.get('department_display', '').lower()
            ]
    except (ImproperlyConfigured, PyMongoError) as exc:
        messages.error(request, f'Could not load students from MongoDB: {exc}')

    return render(request, 'student_list.html', {'students': students, 'query': query})


def student_detail(request, student_id):
    object_id = parse_object_id(student_id)
    if object_id is None:
        messages.error(request, 'Invalid student ID.')
        return redirect('student_list')

    try:
        doc = get_student_collection().find_one({'_id': object_id})
    except (ImproperlyConfigured, PyMongoError) as exc:
        messages.error(request, f'Could not load student from MongoDB: {exc}')
        return redirect('student_list')

    if not doc:
        messages.error(request, 'Student not found.')
        return redirect('student_list')

    student = serialize_student(doc)
    return render(request, 'output.html', {'i': student, 'student': student})


def student_update(request, student_id):
    object_id = parse_object_id(student_id)
    if object_id is None:
        messages.error(request, 'Invalid student ID.')
        return redirect('student_list')

    try:
        collection = get_student_collection()
        doc = collection.find_one({'_id': object_id})
    except (ImproperlyConfigured, PyMongoError) as exc:
        messages.error(request, f'Could not connect to MongoDB: {exc}')
        return redirect('student_list')

    if not doc:
        messages.error(request, 'Student not found.')
        return redirect('student_list')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            student = _build_student_document(form)
            try:
                collection.update_one({'_id': object_id}, {'$set': student})
            except (ImproperlyConfigured, PyMongoError) as exc:
                messages.error(request, f'Could not update student in MongoDB: {exc}')
            else:
                messages.success(request, 'Student updated successfully.')
                return redirect('student_list')
    else:
        form = RegistrationForm(initial=doc)

    return render(
        request,
        'register.html',
        {'form': form, 'is_edit': True, 'student': serialize_student(doc)},
    )


def student_delete(request, student_id):
    object_id = parse_object_id(student_id)
    if object_id is None:
        messages.error(request, 'Invalid student ID.')
        return redirect('student_list')

    try:
        collection = get_student_collection()
        if request.method == 'POST':
            result = collection.delete_one({'_id': object_id})
            if result.deleted_count == 0:
                messages.error(request, 'Student not found.')
            else:
                messages.success(request, 'Student deleted successfully.')
            return redirect('student_list')

        doc = collection.find_one({'_id': object_id})
    except (ImproperlyConfigured, PyMongoError) as exc:
        messages.error(request, f'Could not delete student from MongoDB: {exc}')
        return redirect('student_list')

    if not doc:
        messages.error(request, 'Student not found.')
        return redirect('student_list')

    return render(
        request,
        'student_confirm_delete.html',
        {'student': serialize_student(doc)},
    )
