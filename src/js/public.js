// Public pages only. The admin bundle still uses the Bootstrap plugins.
$(function () {
    var dialog = document.getElementById('confirm');
    if (dialog) {
        $('#logout a[href="#confirm"]').on('click', function (event) {
            event.preventDefault();
            if (dialog.showModal) {
                dialog.hidden = false;
                dialog.showModal();
            } else if (window.confirm($('#confirm-message').text())) {
                window.location.assign(dialog.querySelector('a').href);
            }
        });
        $(dialog).find('button').on('click', function () { dialog.close(); });
    }

    $('[rel="tooltip"][title]').each(function (index) {
        var target = $(this), text = target.attr('title');
        var id = 'public-tip-' + index;
        var tip = $('<div class="tooltip top in" role="tooltip">').attr('id', id)
            .append('<div class="tooltip-arrow"></div>')
            .append($('<div class="tooltip-inner">').text(text));
        function hide() {
            tip.detach();
            target.removeAttr('aria-describedby');
        }
        function show() {
            tip.css({top: 0, left: 0, display: 'block', pointerEvents: 'none'}).appendTo(document.body);
            var pos = target.offset();
            var left = pos.left + (target.outerWidth() - tip.outerWidth()) / 2;
            tip.css({top: pos.top - tip.outerHeight(),
                left: Math.max(0, Math.min(left, document.documentElement.clientWidth - tip.outerWidth()))});
            target.attr('aria-describedby', id);
        }
        target.attr('tabindex', 0).removeAttr('title')
            .on('mouseenter focus', show).on('mouseleave blur', hide)
            .on('keydown', function (e) { if (e.key === 'Escape') hide(); });
    });
});
