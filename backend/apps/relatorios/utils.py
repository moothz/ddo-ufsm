import io
import base64
import mimetypes
from django.http import HttpResponse
from django.template.loader import render_to_string
import weasyprint


def obter_imagem_base64(file_field):
    """
    Converte um FieldFile (FileField / ImageField) em string data URI base64
    para renderização direta e segura dentro dos PDFs do WeasyPrint.
    """
    if not file_field:
        return ''
    try:
        if hasattr(file_field, 'open'):
            file_field.open('rb')
        content = file_field.read()
        if not content:
            return ''
        
        mime_type, _ = mimetypes.guess_type(file_field.name)
        if not mime_type or not mime_type.startswith('image/'):
            mime_type = 'image/jpeg'

        encoded = base64.b64encode(content).decode('utf-8')
        return f"data:{mime_type};base64,{encoded}"
    except Exception:
        return ''
    finally:
        try:
            if hasattr(file_field, 'close'):
                file_field.close()
        except Exception:
            pass


def gerar_pdf(template_name, contexto, filename, request=None, download=False):
    """
    Renderiza um template Django com contexto e retorna uma HttpResponse contendo
    o arquivo PDF gerado pelo WeasyPrint.
    """
    html_string = render_to_string(template_name, contexto, request=request)
    
    # Gera o PDF via WeasyPrint
    pdf_bytes = weasyprint.HTML(string=html_string).write_pdf()

    disposition_type = 'attachment' if download else 'inline'
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'{disposition_type}; filename="{filename}"'
    return response
