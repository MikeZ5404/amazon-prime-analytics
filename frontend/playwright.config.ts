import {defineConfig} from "@playwright/test";
import {fileURLToPath} from "node:url";
export default defineConfig({testDir:"./tests",workers:1,timeout:60000,use:{browserName:"chromium",channel:"msedge",headless:true,viewport:{width:1440,height:1000}},reporter:[["list"],["json",{outputFile:fileURLToPath(new URL("../evidence/14-testing/playwright.json",import.meta.url))}]]});

