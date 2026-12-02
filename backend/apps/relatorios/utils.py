import io
import base64
import mimetypes
from functools import lru_cache
from pathlib import Path
from django.http import HttpResponse
from django.template.loader import render_to_string
import weasyprint


@lru_cache(maxsize=1)
def obter_brasao_ufsm_base64():
    """Retorna o brasão oficial da UFSM em data URI base64."""
    logo_path = Path(__file__).resolve().parent / 'assets' / 'ufsm_brasao.png'
    if not logo_path.exists():
        return ''
    try:
        encoded = base64.b64encode(logo_path.read_bytes()).decode('utf-8')
        return f"data:image/png;base64,{encoded}"
    except Exception:
        return ''


def _normalizar_orientacao_imagem(content, mime_type):
    """Aplica transposição EXIF via Pillow quando possível para fotos de celular."""
    try:
        from PIL import Image, ImageOps

        img = Image.open(io.BytesIO(content))
        img_transposed = ImageOps.exif_transpose(img)
        if img_transposed is not img or img.width > 1600 or img.height > 1600:
            if img_transposed.width > 1600 or img_transposed.height > 1600:
                img_transposed.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            out = io.BytesIO()
            fmt = 'PNG' if mime_type == 'image/png' else 'JPEG'
            if fmt == 'JPEG' and img_transposed.mode in ('RGBA', 'P'):
                img_transposed = img_transposed.convert('RGB')
            img_transposed.save(out, format=fmt, quality=85)
            return out.getvalue(), f"image/{fmt.lower()}"
    except Exception:
        pass
    return content, mime_type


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

        content, mime_type = _normalizar_orientacao_imagem(content, mime_type)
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


def obter_logo_instituicao_base64(config=None):
    """
    Retorna a logo da instituição em data URI base64:
    1. Se houver logo cadastrada em ConfiguracaoSistema, usa essa imagem do S3.
    2. Caso contrário, se a sigla for UFSM, usa o brasão padrão em assets/ufsm_brasao.png.
    3. Para outras instituições sem logo enviada, retorna vazio (template exibe monograma com sigla).
    """
    if config is not None and getattr(config, 'logo', None):
        data_uri = obter_imagem_base64(config.logo)
        if data_uri:
            return data_uri
    sigla = (getattr(config, 'instituicao_sigla', '') or '').strip().upper() if config is not None else 'UFSM'
    if sigla == 'UFSM':
        return obter_brasao_ufsm_base64()
    return ''


def gerar_pdf(template_name, contexto, filename, request=None, download=False):
    """
    Renderiza um template Django com contexto e retorna uma HttpResponse contendo
    o arquivo PDF gerado pelo WeasyPrint.
    """
    from apps.notificacoes.models import ConfiguracaoSistema

    config = ConfiguracaoSistema.get_solo()
    identidade = config.get_identidade_dict(request=request)
    logo_instituicao_base64 = obter_logo_instituicao_base64(config)

    contexto_com_logo = {
        'identidade': identidade,
        'logo_instituicao_base64': logo_instituicao_base64,
        'logo_ufsm_base64': logo_instituicao_base64,
        **contexto,
    }
    html_string = render_to_string(template_name, contexto_com_logo, request=request)

    # Gera o PDF via WeasyPrint
    pdf_bytes = weasyprint.HTML(string=html_string).write_pdf()

    disposition_type = 'attachment' if download else 'inline'
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'{disposition_type}; filename="{filename}"'
    return response
