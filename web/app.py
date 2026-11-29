from __future__ import annotations

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

from config import Settings
from shlink_client import ShlinkClient, ShlinkError
from validators import ValidationError, normalize_short_url, validate_custom_slug, validate_long_url, validate_valid_minutes

settings = Settings.from_env()
app = Flask(__name__)
app.secret_key = settings.web_secret_key
client = ShlinkClient(settings)


def shlink_error_to_http(error: ShlinkError) -> tuple[int, str]:
    if error.error_type.endswith("non-unique-slug"):
        return 409, "自定义短码已被占用，请更换。"
    if error.status_code == 401:
        return 401, "服务端 API Key 无效，请检查容器环境变量。"
    if error.status_code == 404:
        return 404, "未找到对应短链。"
    if error.status_code == 400:
        return 400, error.detail or "短链参数不合法。"
    return 502, f"Shlink API 返回异常：{error.detail or error.title}"


def load_short_urls() -> list[dict]:
    return [normalize_short_url(item) for item in client.list_short_urls()]


@app.route("/health")
def health():
    return jsonify({"status": "pass"}), 200


@app.route("/")
@app.route("/list")
def index():
    short_urls: list[dict] = []
    api_error = ""
    try:
        short_urls = load_short_urls()
    except ShlinkError as error:
        status, api_error = shlink_error_to_http(error)
        app.logger.warning("list short urls failed status=%s type=%s", status, error.error_type)
    except Exception as error:  # noqa: BLE001 - surface degraded UI message only
        app.logger.exception("unexpected list failure")
        api_error = f"暂时无法连接 Shlink 服务：{error}"
    return render_template("index.html", short_urls=short_urls, api_error=api_error)


@app.post("/create")
def create():
    long_url = request.form.get("long_url")
    custom_slug = request.form.get("custom_slug")
    valid_minutes = request.form.get("valid_minutes")
    try:
        clean_url = validate_long_url(long_url)
        clean_slug = validate_custom_slug(custom_slug)
        valid_until = validate_valid_minutes(valid_minutes)
        created = client.create_short_url(clean_url, clean_slug, valid_until)
        item = normalize_short_url(created)
        message = f"创建成功：{item['short_url']}"
        if clean_slug:
            message = f"自定义短码创建成功：{item['short_url']}"
        flash(message, "success")
    except ValidationError as error:
        flash(error.message, "error")
    except ShlinkError as error:
        _, message = shlink_error_to_http(error)
        flash(message, "error")
    except Exception as error:  # noqa: BLE001 - keep UI from leaking internals
        app.logger.exception("create short url failed")
        flash(f"创建失败，请稍后重试：{error}", "error")
    return redirect(url_for("index"))


@app.route("/stats/<short_code>")
def stats(short_code: str):
    visits: list[dict] = []
    total = 0
    error = ""
    try:
        visits, total = client.get_visits(short_code)
    except ValidationError as validation_error:
        error = validation_error.message
    except ShlinkError as shlink_error:
        _, error = shlink_error_to_http(shlink_error)
    except Exception as unexpected:  # noqa: BLE001
        app.logger.exception("stats failed")
        error = f"暂时无法查询访问统计：{unexpected}"
    return render_template("stats.html", short_code=short_code, visits=visits[:10], total=total, error=error)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=settings.web_port, debug=False)
