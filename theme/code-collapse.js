document.addEventListener("DOMContentLoaded", function () {
    const MAX_LINES = 10; // 触发折叠的行数阈值

    document.querySelectorAll("pre code").forEach((codeBlock) => {
        const lines = codeBlock.innerText.split("\n");
        // 去除末尾可能存在的空行干扰
        if (lines[lines.length - 1] === "") lines.pop();

        if (lines.length > MAX_LINES) {
            const pre = codeBlock.parentElement;
            pre.classList.add("collapsible-code", "collapsed");

            const toggleBtn = document.createElement("button");
            toggleBtn.className = "code-collapse-btn";
            toggleBtn.innerText = `展开全部 (${lines.length} 行)`;

            toggleBtn.addEventListener("click", () => {
                const isCollapsed = pre.classList.toggle("collapsed");
                toggleBtn.innerText = isCollapsed
                    ? `展开全部 (${lines.length} 行)`
                    : "收起代码";
            });

            pre.appendChild(toggleBtn);
        }
    });
});
