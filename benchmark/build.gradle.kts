plugins { application }
dependencies {
    implementation(project(":"))
    implementation("com.ibm.icu:icu4j:76.1")
    implementation("org.jsoup:jsoup:1.17.2")
}
application { mainClass.set("Bench") }
tasks.register<JavaExec>("verifyFixtures") {
    classpath = sourceSets.main.get().runtimeClasspath
    mainClass.set("Bench")
    args("fixtures", "fixtures")
}
