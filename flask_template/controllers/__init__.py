from . import auth, design_lab, errors, home, profile, reports, staff


def register_controllers(app):
    """Register every controller (blueprint) here. One line per controller."""
    app.register_blueprint(home.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(reports.bp)
    app.register_blueprint(staff.bp)
    app.register_blueprint(profile.bp)
    app.register_blueprint(errors.bp)
    app.register_blueprint(design_lab.bp)
    app.add_url_rule("/", endpoint="index")
