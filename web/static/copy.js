document.addEventListener("click", async (event) => {
  const button = event.target.closest("button.copy");
  if (!button) {
    return;
  }
  const value = button.dataset.copy || "";
  try {
    await navigator.clipboard.writeText(value);
    button.textContent = "已复制";
  } catch (error) {
    button.textContent = "复制失败";
  }
  setTimeout(() => {
    button.textContent = "复制";
  }, 1500);
});
