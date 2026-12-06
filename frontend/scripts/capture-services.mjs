import {chromium} from 'playwright';
import {readFileSync,mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../../',import.meta.url));
const destination=root+'evidence/';
const browser=await chromium.launch({channel:'msedge',headless:true});
const page=await browser.newPage({viewport:{width:1600,height:1100}});
try {
 if(process.argv.includes('airflow')) {
  const env=Object.fromEntries(readFileSync(root+'.env','utf8').split(/\r?\n/).filter(x=>x.includes('=')).map(x=>[x.slice(0,x.indexOf('=')),x.slice(x.indexOf('=')+1)]));
  await page.goto('http://127.0.0.1:8080/login/');
  await page.locator('#username').fill('admin');
  await page.locator('#password').fill(env.AIRFLOW_ADMIN_PASSWORD);
  await page.getByRole('button',{name:/sign in/i}).click();
  for(const dag of ['amazon_prime_ml_training','amazon_prime_etl_pipeline']) {
   await page.goto('http://127.0.0.1:8080/dags/'+dag+'/grid');
   await page.waitForLoadState('networkidle');
   await page.screenshot({path:destination+'13-kubernetes/'+dag+'-browser.png',fullPage:true});
  }
 } else {
  mkdirSync(destination+'10-mlflow',{recursive:true});
  await page.goto('http://127.0.0.1:5000');
  await page.waitForLoadState('networkidle');
  await page.screenshot({path:destination+'10-mlflow/experiments-browser.png',fullPage:true});
  await page.goto('http://127.0.0.1:5000/#/models/amazon-prime-audience');
  await page.waitForLoadState('networkidle');
  await page.screenshot({path:destination+'10-mlflow/registry-browser.png',fullPage:true});
 }
} finally {await browser.close();}
