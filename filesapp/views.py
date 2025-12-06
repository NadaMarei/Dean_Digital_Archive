# filesapp/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, Http404
from django.urls import reverse
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.contrib import messages
from .models import ManagedFile
from .forms import UploadFileForm, EditFileForm
import os
import email
import imaplib
from django.db.models import Count, Sum, Q
import os
from django.db import models


def dashboard(request):
    """Dashboard with file statistics and analytics"""
    files = ManagedFile.objects.all()
    
    total_files = files.count()
    total_size = 0
    
    # Calculate total file size
    for f in files:
        if f.file and os.path.exists(f.file.path):
            total_size += os.path.getsize(f.file.path)
    
    # File count by extension
    file_extensions = {}
    for f in files:
        ext = os.path.splitext(f.filename())[-1].lower() or "No extension"
        if ext:
            file_extensions[ext] = file_extensions.get(ext, 0) + 1
    
    # Sort by count (top 5)
    top_extensions = sorted(file_extensions.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # Calculate percentages for each extension
    if total_files > 0:
        top_extensions = [(ext, count, int((count / total_files) * 100)) for ext, count in top_extensions]
    else:
        top_extensions = [(ext, count, 0) for ext, count in top_extensions]  # Ensure 0, not None
    
    # Recent files
    recent_files = files.order_by('-uploaded_at')[:5]
    
    # Convert size to human readable format
    def format_size(bytes_size):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024:
                return f"{bytes_size:.1f} {unit}"
            bytes_size /= 1024
        return f"{bytes_size:.1f} TB"
    
    context = {
        'total_files': total_files,
        'total_size': format_size(total_size),
        'total_size_bytes': total_size,
        'recent_files': recent_files,
        'top_extensions': top_extensions,
    }
    return render(request, 'filesapp/dashboard.html', context)

def file_list(request):
    files = ManagedFile.objects.order_by("-uploaded_at")
    
    # Add search functionality
    search_query = request.GET.get('q', '').strip()
    if search_query:
        files = files.filter(
            models.Q(name__icontains=search_query) | 
            models.Q(description__icontains=search_query)
        )
    
    context = {
        'files': files,
        'search_query': search_query,
    }
    return render(request, "filesapp/file_list.html", context)

def file_upload(request):
    if request.method == "POST":
        form = UploadFileForm(request.POST, request.FILES)
        if form.is_valid():
            instance = form.save(commit=False)
            if not instance.name:
                instance.name = request.FILES["file"].name
            instance.save()
            messages.success(request, "File uploaded successfully.")
            return redirect("file_list")
    else:
        form = UploadFileForm()
    return render(request, "filesapp/file_upload.html", {"form": form})

def file_view(request, pk):
    obj = get_object_or_404(ManagedFile, pk=pk)
    file_path = obj.file.path
    if not os.path.exists(file_path):
        raise Http404("File not found")
    return FileResponse(open(file_path, "rb"), as_attachment=False, filename=obj.filename())

def file_download(request, pk):
    obj = get_object_or_404(ManagedFile, pk=pk)
    file_path = obj.file.path
    if not os.path.exists(file_path):
        raise Http404("File not found")
    return FileResponse(open(file_path, "rb"), as_attachment=True, filename=obj.filename())

def file_edit(request, pk):
    obj = get_object_or_404(ManagedFile, pk=pk)
    if request.method == "POST":
        form = EditFileForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "File details updated.")
            return redirect("file_list")
    else:
        form = EditFileForm(instance=obj)
    return render(request, "filesapp/file_edit.html", {"form": form, "file_obj": obj})

def file_delete(request, pk):
    obj = get_object_or_404(ManagedFile, pk=pk)
    if request.method == "POST":
        obj.file.delete(save=False)
        obj.delete()
        messages.success(request, "File deleted.")
        return redirect("file_list")
    return render(request, "filesapp/file_delete.html", {"file_obj": obj})

def email_sync(request):
    """
    Sync emails from Outlook, Gmail, or other IMAP providers.
    Fetches attachments and stores them locally.
    """
    if request.method == "POST":
        host = request.POST.get("host", "").strip()
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "").strip()
        mailbox = request.POST.get("mailbox", "INBOX").strip()

        # Validate inputs
        if not all([host, username, password]):
            messages.error(request, "All fields are required.")
            return render(request, "filesapp/email_sync.html")

        try:
            # Connect to IMAP server with SSL
            mail = imaplib.IMAP4_SSL(host, 993)
            mail.login(username, password)
            mail.select(mailbox)
            
            # Search for unseen emails
            result, data = mail.search(None, "UNSEEN")
            
            if result != "OK":
                messages.error(request, "Failed to search mailbox.")
                mail.logout()
                return redirect("file_list")
            
            ids = data[0].split()
            imported_count = 0
            storage = FileSystemStorage(location=settings.FILE_STORAGE_ROOT)
            
            # Process each email
            for num in ids:
                result, msg_data = mail.fetch(num, "(RFC822)")
                if result != "OK":
                    continue
                
                try:
                    msg = email.message_from_bytes(msg_data[0][1])
                    subject = msg.get("Subject", "No Subject")
                    sender = msg.get("From", "Unknown")
                    
                    # Extract and save attachments
                    for part in msg.walk():
                        if part.get_content_disposition() == "attachment":
                            filename = part.get_filename()
                            if not filename:
                                continue
                            
                            content = part.get_payload(decode=True)
                            saved_name = storage.save(filename, content)
                            
                            # Create ManagedFile entry
                            ManagedFile.objects.create(
                                file=saved_name,
                                name=filename,
                                description=f"From: {sender} | Subject: {subject}",
                            )
                            imported_count += 1
                except Exception as e:
                    continue
            
            mail.logout()
            
            if imported_count > 0:
                messages.success(request, f"Successfully imported {imported_count} attachment(s) from Outlook.")
            else:
                messages.info(request, "No attachments found in recent emails.")
                
        except imaplib.IMAP4.error as e:
            messages.error(request, f"IMAP login failed: {str(e)}. Check your credentials and ensure IMAP is enabled.")
        except Exception as e:
            messages.error(request, f"Email sync failed: {str(e)}")
        
        return redirect("file_list")

    return render(request, "filesapp/email_sync.html")
