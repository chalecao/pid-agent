import { test, expect } from "@playwright/test";

test.describe("Multica Agent Workflow E2E Tests", () => {
  test.beforeEach(async ({ page }) => {
    // 访问首页，应该重定向到 /dashboard
    await page.goto("http://localhost:3000");
    await page.waitForURL("**/dashboard");
  });

  test("should display dashboard", async ({ page }) => {
    // 检查页面标题
    await expect(page.locator("h4")).toContainText("执行看板");
    
    // 检查新建执行按钮
    await expect(page.getByRole("button", { name: "新建执行" })).toBeVisible();
  });

  test("should navigate to settings page", async ({ page }) => {
    // 点击设置菜单
    await page.getByText("设置").click();
    
    // 等待页面加载
    await page.waitForURL("**/settings");
    
    // 检查页面标题
    await expect(page.locator("h4")).toContainText("模型配置");
    
    // 检查新增模型按钮
    await expect(page.getByRole("button", { name: "新增模型" })).toBeVisible();
  });
});
