from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from bson.objectid import ObjectId
import json
import os
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from .db import projects_collection, tasks_collection, comments_collection

# Helper to secure views and check if a user is part of a project
def check_project_membership(user, project_doc):
    if user.is_superuser or project_doc.get('owner_id') == user.id:
        return True
    return user.id in project_doc.get('members', [])

@login_required
def dashboard(request):
    """Lists only the projects the logged-in user belongs to and handles project creation."""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        if name:
            projects_collection.insert_one({
                "name": name,
                "description": description,
                "owner_id": request.user.id,
                "members": [request.user.id]  # Creator is automatically a member
            })
            return redirect('dashboard')

    # Fetch projects where user is owner OR a member
    all_projects = list(projects_collection.find({
        "$or": [{"owner_id": request.user.id}, {"members": request.user.id}]
    }))
    
    for p in all_projects:
        p['id_str'] = str(p['_id'])
        
    return render(request, 'tracker/dashboard.html', {'projects': all_projects})

@login_required
def project_board(request, project_id):
    """Renders the Kanban board with creation modals for tasks and member management."""
    project = projects_collection.find_one({"_id": ObjectId(project_id)})
    if not project or not check_project_membership(request.user, project):
        return HttpResponseForbidden("Access Denied: You are not a member of this project scope.")

    # Handle Task Creation Form Post
    if request.method == 'POST' and 'create_task' in request.POST:
        title = request.POST.get('title')
        desc = request.POST.get('description')
        assigned_username = request.POST.get('assigned_to')
        
        assigned_user = User.objects.filter(username=assigned_username).first()
        assigned_id = assigned_user.id if assigned_user else None

        if title:
            tasks_collection.insert_one({
                "project_id": project_id,
                "title": title,
                "description": desc,
                "status": "TODO",
                "assigned_to": assigned_id,
                "assigned_name": assigned_username if assigned_user else "Unassigned"
            })
            return redirect('project_board', project_id=project_id)

    # Handle Adding a New Member to the Project
    if request.method == 'POST' and 'add_member' in request.POST:
        username = request.POST.get('username')
        user_to_add = User.objects.filter(username=username).first()
        if user_to_add:
            projects_collection.update_one(
                {"_id": ObjectId(project_id)},
                {"$addToSet": {"members": user_to_add.id}}
            )
        return redirect('project_board', project_id=project_id)

    # Fetch and filter tasks belonging to this project
    all_tasks = list(tasks_collection.find({"project_id": project_id}))
    for t in all_tasks:
        t['id_str'] = str(t['_id'])
        # Fetch comment counts for badge rendering
        t['comment_count'] = comments_collection.count_documents({"task_id": t['id_str']})

    context = {
        'project': project,
        'project_id': project_id,
        'todo_tasks': [t for t in all_tasks if t.get('status') == 'TODO'],
        'progress_tasks': [t for t in all_tasks if t.get('status') == 'IN_PROGRESS'],
        'done_tasks': [t for t in all_tasks if t.get('status') == 'DONE'],
        'all_users': User.objects.all()
    }
    return render(request, 'tracker/board.html', context)

@csrf_exempt
@login_required
def update_task_status(request):
    """Secure endpoint verifying membership restrictions before updating status."""
    if request.method == 'POST':
        data = json.loads(request.body)
        task_id = data.get('task_id')
        new_status = data.get('status')
        
        task = tasks_collection.find_one({"_id": ObjectId(task_id)})
        if not task:
            return JsonResponse({"status": "error", "message": "Task not found"}, status=404)
            
        project = projects_collection.find_one({"_id": ObjectId(task['project_id'])})
        if not check_project_membership(request.user, project):
            return JsonResponse({"status": "error", "message": "Unauthorized access"}, status=403)

        tasks_collection.update_one(
            {"_id": ObjectId(task_id)},
            {"$set": {"status": new_status}}
        )
        return JsonResponse({"status": "success"})
    return JsonResponse({"status": "error"}, status=400)

@login_required
def task_details_and_comments(request, task_id):
    """View details of a task, post actions, and manage file uploads."""
    task = tasks_collection.find_one({"_id": ObjectId(task_id)})
    project = projects_collection.find_one({"_id": ObjectId(task['project_id'])})
    
    if not check_project_membership(request.user, project):
        return HttpResponseForbidden("Unauthorized access profile.")

    # 1. Handle Text Comments Form Submission
    if request.method == 'POST' and 'comment_text' in request.POST:
        comment_text = request.POST.get('comment_text')
        if comment_text:
            comments_collection.insert_one({
                "task_id": task_id,
                "author": request.user.username,
                "text": comment_text,
            })
        return redirect('task_detail', task_id=task_id)

    # 2. Handle File Attachment Upload Form Submission
    if request.method == 'POST' and request.FILES.get('attached_file'):
        uploaded_file = request.FILES['attached_file']
        
        # Save securely to local media directory root matching setting arrays
        fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'attachments'))
        filename = fs.save(uploaded_file.name, uploaded_file)
        file_url = os.path.join(settings.MEDIA_URL, 'attachments', filename).replace('\\', '/')

        # Push file tracking string array directly inside the MongoDB Task document
        tasks_collection.update_one(
            {"_id": ObjectId(task_id)},
            {"$push": {"attachments": {
                "name": uploaded_file.name,
                "url": file_url,
                "uploaded_by": request.user.username
            }}}
        )
        return redirect('task_detail', task_id=task_id)

    # Re-fetch updated task object context data layout models from cluster
    updated_task = tasks_collection.find_one({"_id": ObjectId(task_id)})
    comments = list(comments_collection.find({"task_id": task_id}))
    
    return render(request, 'tracker/task_detail.html', {'task': updated_task, 'comments': comments})