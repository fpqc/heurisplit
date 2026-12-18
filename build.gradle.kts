plugins { kotlin("jvm") version "2.5.0" }
group = "io.github.fpqc"
version = "0.1.0-SNAPSHOT"

allprojects { repositories { mavenCentral() } }
kotlin { compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_1_8) } }
tasks.withType<JavaCompile>().configureEach { options.release.set(8) }
dependencies { testImplementation(kotlin("test-junit")) }
tasks.check { dependsOn(":benchmark:verifyFixtures") }
