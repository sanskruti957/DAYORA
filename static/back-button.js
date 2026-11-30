
(function () {
    // Don't show the back button on the main dashboard
    if (window.location.pathname === "/dashboard") return;

    const button = document.createElement("button");

    button.innerHTML = "← Back";
    button.setAttribute("aria-label", "Go back");

    button.style.cssText = `
        position: fixed;
        right: 25px;
        bottom: 25px;
        z-index: 9999;
        padding: 13px 23px;
        border: 1px solid #d8e1d4;
        border-radius: 30px;
        background: #66846b;
        color: white;
        font-size: 15px;
        font-weight: 600;
        cursor: pointer;
        box-shadow: 0 4px 14px rgba(50, 75, 55, 0.18);
    `;

    button.addEventListener("click", function () {
        const previousPage = document.referrer;

        if (previousPage) {
            try {
                const previousURL = new URL(previousPage);

                if (previousURL.origin === window.location.origin) {
                    window.history.back();
                    return;
                }
            } catch (error) {}
        }

        window.location.href = "/dashboard";
    });

    document.body.appendChild(button);
})();
