from django.http import JsonResponse

def AjaxMsg(code=200, msg='success', data=None):
    if data is None:
        return JsonResponse({'code': code,'msg': msg}, json_dumps_params={'ensure_ascii':False})
    else:
        return JsonResponse({'code': code,'msg': msg, 'data': data}, json_dumps_params={'ensure_ascii':False})