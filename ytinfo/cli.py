"""CLI interface for ytinfo"""
import click
from typing import Optional
from .core import (
    Storage,
    YouTubeScanner,
    validate_channel_name,
    validate_regex_pattern,
)


@click.group()
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Enable verbose output",
)
@click.pass_context
def cli(ctx: click.Context, verbose: bool):
    """
    ytinfo - Track YouTube series episodes by regex pattern

    Scan channels, detect new videos, and list episode URLs.
    """
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose


@cli.command()
@click.argument("channel")
@click.option(
    "--pattern",
    "-p",
    required=True,
    help="Regex pattern to match series (e.g., '第\\d+話')",
)
@click.option(
    "--series-name",
    "-n",
    help="Name for this series (default: auto-generated from pattern)",
)
@click.option(
    "--limit",
    "-l",
    type=int,
    default=100,
    help="Maximum videos to scan (default: 100)",
)
@click.pass_context
def scan(ctx: click.Context, channel: str, pattern: str, series_name: Optional[str], limit: int):
    """
    Scan a YouTube channel for videos matching the regex pattern.

    CHANNEL: Channel handle (e.g., @MechanicalMarie)

    Examples:

        # Scan for mini anime series
        ytinfo scan @MechanicalMarie -p '⚙ミニアニメ⚙ 第\\d+話'

        # Scan for next episode previews
        ytinfo scan @MechanicalMarie -p '第\\d+話「.*?」WEB次回予告'

        # Custom series name
        ytinfo scan @MechanicalMarie -p '第\\d+話「.*?」WEB次回予告' -n '次回予告'
    """
    verbose = ctx.obj.get("verbose", False)

    # Validation
    if not validate_channel_name(channel):
        raise click.BadParameter("Channel must start with '@'")

    if not validate_regex_pattern(pattern):
        raise click.BadParameter(f"Invalid regex pattern: {pattern}")

    if series_name is None:
        # Auto-generate series name from pattern (simple heuristic)
        series_name = pattern.replace("\\d+", "n").replace("\\d", "n")
        series_name = series_name[:20]  # Limit length

    storage = Storage()
    scanner = YouTubeScanner(verbose=verbose)

    try:
        # Scan for videos
        click.echo(f"Scanning {channel}...", err=True)

        existing_videos = storage.get_videos(channel, series_name)
        videos = scanner.scan_channel(channel, pattern, limit)

        if not videos:
            click.echo(f"No videos found matching pattern: {pattern}", err=True)
            return

        # Get channel ID
        channel_id = scanner.extract_channel_id(channel)

        # Create/update channel and series
        storage.create_or_update_channel(channel, channel_id)
        storage.create_or_update_series(channel, series_name, pattern)

        # Save videos
        storage.save_videos(channel, series_name, videos)
        storage.save()

        # Report
        new_count = max(0, len(videos) - len(existing_videos))

        click.echo(f"Found {len(videos)} video(s), {new_count} new", err=True)
        click.echo(f"Series saved: {series_name}", err=True)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.argument("channel")
@click.option(
    "--pattern",
    "-p",
    required=True,
    help="Regex pattern to match series (e.g., '第\\d+話')",
)
@click.option(
    "--limit",
    "-l",
    type=int,
    default=100,
    help="Maximum videos to scan (default: 100)",
)
@click.option(
    "--color/--no-color",
    default=True,
    help="Use color output (default: enabled)",
)
@click.pass_context
def diff(
    ctx: click.Context, channel: str, pattern: str,
    limit: int, color: bool
):
    """
    Scan and show only new videos not in storage.

    CHANNEL: Channel handle (e.g., @MechanicalMarie)

    Examples:

        # Show new videos
        ytinfo diff @MechanicalMarie -p '⚙ミニアニメ⚙ 第\\d+話'

        # Plain output (suitable for piping)
        ytinfo diff @MechanicalMarie -p '第\\d+話' --no-color
    """
    verbose = ctx.obj.get("verbose", False)

    # Validation
    if not validate_channel_name(channel):
        raise click.BadParameter("Channel must start with '@'")

    if not validate_regex_pattern(pattern):
        raise click.BadParameter(f"Invalid regex pattern: {pattern}")

    storage = Storage()
    scanner = YouTubeScanner(verbose=verbose)

    # Generate series name same as scan
    series_name = pattern.replace("\\d+", "n").replace("\\d", "n")
    series_name = series_name[:20]

    try:
        click.echo(f"Scanning {channel} for new videos...", err=True)

        existing_videos = storage.get_videos(channel, series_name)
        updated_videos = scanner.scan_channel(channel, pattern, limit)

        # Find videos not in existing
        existing_ids = {v.id for v in existing_videos}
        new_videos = [v for v in updated_videos if v.get("id") not in existing_ids]

        if new_videos:
            click.echo(f"Found {len(new_videos)} new video(s):\n", err=True)

            for video in new_videos:
                title = video.get("title", "")
                url = video.get("url", "")
                duration = video.get("duration", 0)
                episode = video.get("episode", "?")

                # Color-coded episode
                ep_str = click.style(f"#{episode}", fg="yellow", bold=True) if color else f"#{episode}"

                if duration:
                    duration_str = f"{duration:.0f}s"
                else:
                    duration_str = "??s"

                click.echo(
                    f"  {ep_str} {title} {duration_str}\n"
                    f"  {url}\n"
                )

            # Update storage
            if new_videos:
                storage.create_or_update_channel(
                    channel, scanner.extract_channel_id(channel)
                )
                storage.create_or_update_series(channel, series_name, pattern)
                storage.save_videos(channel, series_name, updated_videos)
                storage.save()
        else:
            click.echo("No new videos found.", err=True)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.argument("channel")
@click.option(
    "--series",
    "-s",
    help="Series name to list (optional, lists all if omitted)",
)
@click.option(
    "--format",
    "fmt",
    type=click.Choice(["urls", "table", "json"]),
    default="table",
    help="Output format (default: table)",
)
@click.pass_context
def list(ctx: click.Context, channel: str, series: Optional[str], fmt: str):
    """
    List stored video URLs for a channel.

    CHANNEL: Channel handle (e.g., @MechanicalMarie)

    Examples:

        # List all series
        ytinfo list @MechanicalMarie

        # List specific series
        ytinfo list @MechanicalMarie --series 'ミニアニメ'

        # Output URL list (suitable for piping)
        ytinfo list @MechanicalMarie --format urls

        # JSON output
        ytinfo list @MechanicalMarie --format json
    """
    storage = Storage()

    # Validation
    if not validate_channel_name(channel):
        raise click.BadParameter("Channel must start with '@'")

    channel_data = storage.get_channel(channel)

    if not channel_data:
        click.echo(f"No data found for channel: {channel}", err=True)
        return

    if series and series not in channel_data.series:
        click.echo(f"No series '{series}' found in channel: {channel}", err=True)
        return

    try:
        if fmt == "urls":
            # Output as plain URL list
            urls = storage.format_video_urls(channel, series)
            click.echo(urls)

        elif fmt == "json":
            # Output as JSON
            import json
            from ytinfo.core.storage import State
            videos = storage.get_videos(channel, series)
            # Convert Video dataclasses to dicts for JSON serialization
            videos_dict = [
                {
                    "id": v.id,
                    "title": v.title,
                    "url": v.url,
                    "episode": v.episode,
                    "duration": v.duration,
                }
                for v in videos
            ]
            click.echo(json.dumps(videos_dict, indent=2, ensure_ascii=False))

        else:  # table
            if series:
                # Single series
                series_data = channel_data.series[series]
                click.echo(f"Series: {series}", err=True)
                click.echo(f"Videos: {series_data.video_count}\n", err=True)

                for i, video in enumerate(series_data.videos, 1):
                    episode = video.episode or "?"
                    title = video.title
                    url = video.url
                    duration = video.duration

                    duration_str = f"{duration:.0f}s" if duration else "??s"

                    click.echo(
                        f"{i:2d}. #{episode} {title} {duration_str}\n"
                        f"    {url}\n"
                    )
            else:
                # All series in this channel
                click.echo(f"Channel: {channel}", err=True)
                click.echo(f"Series count: {len(channel_data.series)}\n", err=True)

                for series_name, series_data in sorted(channel_data.series.items()):
                    video_count = series_data.video_count
                    pattern = series_data.pattern
                    last_updated = series_data.last_updated or "never"

                    click.echo(
                        f"  {series_name}\n"
                        f"    Videos: {video_count}\n"
                        f"    Pattern: {pattern}\n"
                        f"    Updated: {last_updated}\n"
                    )

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


if __name__ == "__main__":
    cli()