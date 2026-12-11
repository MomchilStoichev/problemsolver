from flask import Blueprint, render_template

bp = Blueprint("errors", __name__)

# What to tell the person for each error, in plain Bulgarian.
MESSAGES = {
    403: ("Нямате достъп", "Тази страница е за друга служба или роля."),
    404: (
        "Тази страница не съществува",
        "Може сигналът да е изтрит или адресът да е грешен.",
    ),
    413: (
        "Снимката е твърде голяма",
        "Опитайте с по-малка снимка (до 10 MB) или снимайте отново с телефона.",
    ),
}


@bp.app_errorhandler(403)
@bp.app_errorhandler(404)
@bp.app_errorhandler(413)
def show_error(error):
    """Show a friendly page with a way back instead of Flask's plain one."""
    title, text = MESSAGES[error.code]
    return render_template("errors/error.html", title=title, text=text), error.code
