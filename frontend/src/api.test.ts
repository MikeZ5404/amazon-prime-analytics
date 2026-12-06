import {describe,it,expect} from "vitest";
import {queryString} from "./api";
describe("combined catalog filters",()=>{
 it("preserves accented genres and excludes unset filters",()=>{
   const query=new URLSearchParams(queryString({genre:"Acción & Drama",year:"2020",country:"",q:"100%"}));
   expect(query.get("genre")).toBe("Acción & Drama");
   expect(query.has("country")).toBe(false);
   expect(query.get("q")).toBe("100%");
 });
});

