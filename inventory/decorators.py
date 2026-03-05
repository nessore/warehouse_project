from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages

def role_required(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            try:
                profile = request.user.profile
                if profile.role and profile.role.code in allowed_roles:
                    return view_func(request, *args, **kwargs)
                else:
                    messages.error(request, 'Недостаточно прав для выполнения этой операции')
                    return redirect('dashboard')
            except Exception:
                messages.error(request, 'Профиль пользователя не найден')
                return redirect('login')
        return wrapper
    return decorator

def warehouse_access_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        try:
            profile = request.user.profile
            if profile.warehouse_access:
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, 'Нет доступа к складу')
                return redirect('dashboard')
        except Exception:
            return redirect('login')
    return wrapper