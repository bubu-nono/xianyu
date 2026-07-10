"""
Delombok 脚本：移除所有 Lombok 注解，生成手写 getter/setter/builder/logger/constructor
"""
import re
import os
import shutil

SERVER_DIR = "E:/work/xianyu/xianyu-server"
SRC_DIR = SERVER_DIR + "/src/main/java"

def log(msg):
    print(f"[delombok] {msg}")


def process_file(path):
    """处理单个 Java 文件，移除 Lombok 并添加手写代码"""
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    original = content
    lines = content.split("\n")
    new_lines = []
    imports_to_add = []
    has_data = "import lombok.Data" in content
    has_builder = "import lombok.Builder" in content
    has_noargs = "import lombok.NoArgsConstructor" in content
    has_allargs = "import lombok.AllArgsConstructor" in content
    has_slf4j = "import lombok.extern.slf4j.Slf4j" in content or "import lombok.extern.java.Log" in content
    has_required = "import lombok.RequiredArgsConstructor" in content
    has_getter = "import lombok.Getter" in content
    has_setter = "import lombok.Setter" in content

    # Check if this is an entity-style class (needs getters/setters/builder)
    class_name = None
    fields = []
    is_class = False
    has_lombok = has_data or has_builder or has_noargs or has_allargs or has_slf4j or has_required

    if not has_lombok:
        return False

    # Find the class name and fields
    class_match = re.search(r'(public|private)s+(abstracts+)?classs+(w+)', content)
    if class_match:
        class_name = class_match.group(3)
        is_class = True

    # Find all fields
    field_pattern = re.compile(r'^s+privates+(S+(?:s*<[^>]*>)?)s+(w+)s*;', re.MULTILINE)
    fields = field_pattern.findall(content)

    log(f"  Processing: {os.path.basename(path)} (class={class_name}, fields={len(fields)})")

    # Remove Lombok import lines
    lines = [l for l in lines if not l.strip().startswith("import lombok")]

    # Remove @Data, @Builder, @NoArgsConstructor, @AllArgsConstructor, @Slf4j, @RequiredArgsConstructor, @Getter, @Setter
    annotation_patterns = [
        "@Data", "@Builder", "@NoArgsConstructor", "@AllArgsConstructor",
        "@Getter", "@Setter",
    ]
    # Handle @Slf4j separately because it has a different import pattern
    # Handle @RequiredArgsConstructor

    new_lines = []
    skip_next = False
    for i, line in enumerate(lines):
        stripped = line.strip()

        if skip_next:
            skip_next = False
            continue

        # Skip Lombok annotations
        if any(stripped == ann or stripped.startswith(ann + "(") for ann in annotation_patterns):
            continue
        if stripped == "@RequiredArgsConstructor" or stripped.startswith("@RequiredArgsConstructor("):
            continue
        if stripped in ("@Slf4j", "@Log", "@Slf4j(topic = ...)") or stripped.startswith("@Slf4j("):
            continue

        new_lines.append(line)

    # Now we need to generate boilerplate code
    # We'll add it before the closing brace of the class
    result = "\n".join(new_lines)

    # Generate getter/setter methods if @Data was present
    if has_data and class_name and fields:
        boilerplate = generate_getters_setters(fields, class_name)

        # Find the last closing brace
        if result.rstrip().endswith("}"):
            result = result.rstrip()[:-1].rstrip() + "\n"
            result += boilerplate
            result += "}\n"

    # Generate builder if @Builder was present
    if has_builder and class_name and fields:
        builder_code = generate_builder(fields, class_name)
        # Insert before closing
        if result.rstrip().endswith("}"):
            result = result.rstrip()[:-1].rstrip() + "\n"
            result += builder_code
            result += "}\n"

    # Generate all-args constructor if needed
    if has_allargs and class_name and fields and not has_data:
        ctor = generate_allargs_constructor(fields, class_name)
        result = insert_before_first_field(result, ctor)

    # Generate no-args constructor if needed
    if has_noargs and class_name:
        ctor = f"    public {class_name}() {{}}\n\n"
        result = insert_before_first_field(result, ctor)

    # Generate required-args constructor
    if has_required and class_name and fields:
        # Find fields that are final (for RequiredArgsConstructor)
        final_fields = [f for f in fields if "final" in f[0] or True]  # Simplified
        ctor = generate_allargs_constructor(fields, class_name)
        result = insert_before_first_field(result, ctor)

    # Add logger
    if has_slf4j or ("@Slf4j" in original):
        logger_line = f"    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger({class_name}.class);\n"
        result = insert_after_class_declaration(result, logger_line)

        # Add log import
        import_line = "import org.slf4j.Logger;\nimport org.slf4j.LoggerFactory;\n"
        result = add_import(result, import_line)

    if result != original:
        with open(path, "w", encoding="utf-8") as f:
            f.write(result)
        return True
    return False


def generate_getters_setters(fields, class_name):
    """生成 getter/setter 方法"""
    code = "\n"
    for field_type, field_name in fields:
        cap_name = field_name[0].upper() + field_name[1:]
        # Getter
        code += f"    public {field_type} get{cap_name}() {{\n"
        code += f"        return {field_name};\n"
        code += f"    }}\n\n"
        # Setter
        code += f"    public void set{cap_name}({field_type} {field_name}) {{\n"
        code += f"        this.{field_name} = {field_name};\n"
        code += f"    }}\n\n"
    return code


def generate_builder(fields, class_name):
    """生成 builder 模式"""
    code = f"\n    public static Builder builder() {{\n"
    code += f"        return new Builder();\n"
    code += f"    }}\n\n"
    code += f"    public static class Builder {{\n"
    for field_type, field_name in fields:
        code += f"        private {field_type} {field_name};\n"
    code += "\n"
    for field_type, field_name in fields:
        cap_name = field_name[0].upper() + field_name[1:]
        code += f"        public Builder {field_name}({field_type} {field_name}) {{\n"
        code += f"            this.{field_name} = {field_name};\n"
        code += f"            return this;\n"
        code += f"        }}\n"
    code += "\n"
    code += f"        public {class_name} build() {{\n"
    code += f"            {class_name} obj = new {class_name}();\n"
    for _, field_name in fields:
        code += f"            obj.{field_name} = this.{field_name};\n"
    code += f"            return obj;\n"
    code += f"        }}\n"
    code += f"    }}\n"
    return code


def generate_allargs_constructor(fields, class_name):
    """生成全参构造函数"""
    params = ", ".join(f"{ft} {fn}" for ft, fn in fields)
    assigns = "\n".join(f"        this.{fn} = {fn};" for _, fn in fields)
    code = f"\n    public {class_name}({params}) {{\n{assigns}\n    }}\n\n"
    return code


def insert_before_first_field(text, code_to_insert):
    """在第一个字段定义之前插入代码"""
    pattern = re.compile(r'^(s+privates+S+s+w+s*;)$', re.MULTILINE)
    m = pattern.search(text)
    if m:
        pos = m.start()
        return text[:pos] + code_to_insert + text[pos:]
    return code_to_insert + text


def insert_after_class_declaration(text, code_to_insert):
    """在类声明之后插入代码"""
    pattern = re.compile(r'^(s*(?:public|private)s+(?:abstracts+)?classs+w+.*{)$', re.MULTILINE)
    m = pattern.search(text)
    if m:
        pos = m.end()
        return text[:pos] + "\n" + code_to_insert + text[pos:]
    return text + "\n" + code_to_insert


def add_import(text, import_line):
    """添加 import 语句"""
    # Find last import line
    lines = text.split("\n")
    last_import_idx = -1
    for i, line in enumerate(lines):
        if line.strip().startswith("import "):
            last_import_idx = i
    if last_import_idx >= 0:
        lines.insert(last_import_idx + 1, import_line.strip())
        return "\n".join(lines)
    return import_line + text


def main():
    # Also remove lombok from pom.xml
    pom_path = SERVER_DIR + "/pom.xml"
    with open(pom_path, "r", encoding="utf-8") as f:
        pom = f.read()
    # Remove lombok dependency
    pom = re.sub(
        r'<!-- Lombok -->.*?</dependency>\n',
        '',
        pom,
        flags=re.DOTALL
    )
    # Remove annotation processor path for lombok
    pom = re.sub(
        r'<path>.*?lombok.*?</path>\n',
        '',
        pom
    )
    with open(pom_path, "w", encoding="utf-8") as f:
        f.write(pom)
    log("Removed Lombok from pom.xml")

    # Process all Java files
    count = 0
    for root, dirs, files in os.walk(SRC_DIR):
        for f in files:
            if f.endswith(".java"):
                path = os.path.join(root, f)
                try:
                    if process_file(path):
                        count += 1
                except Exception as e:
                    log(f"Error processing {f}: {e}")

    log(f"Processed {count} files")


if __name__ == "__main__":
    main()
